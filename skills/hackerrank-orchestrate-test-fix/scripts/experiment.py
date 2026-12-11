#!/usr/bin/env python3
"""One round of the improvement loop in one command: run, check, score, diff, decide, record.

  experiment.py --id E7 --hypothesis "late-recorded backups counted as present" \
    --change "decide/state.py::state_at_cutoff - also require recorded_at <= cutoff" --class A \
    --baseline runs/baseline_1405.csv --run-cmd "python code/main.py --from-cache --out {out}" \
    --labels dataset/sample_output.csv --id-col id --field decision [--field risk] \
    --split runs/split.json --noise-floor runs/noise.json [--ceiling-rows R07,R12]

Steps:
  1. refuses to start if the baseline is missing, the split hash no longer matches its inputs,
     or the output path already exists (it never writes over the baseline or an earlier run)
  2. runs --run-cmd with {out} -> runs/<id>.csv under --timeout; records exit code, duration and
     the last 30 stderr lines. A crash or a missing output is verdict FAIL
  3. preflight.py --contract docs/CONTRACT.md on the new output; a contract FAIL is REVERT
  4. scores tune/check/all per field, diffs against the baseline (FIXED/BROKE/CHURN, blast radius
     on labelled sample rows and on unlabelled eval rows) and applies the keep rule (optlib.py):
     tune gain above the tune noise floor, no check drop beyond the check floor, BROKE 0 or
     explained with --explain-broke. --fixes-defect marks a contract/safety fix (KEEP at 1 row)
  5. appends a change record to docs/experiments.md (COUNTERFACTUAL is TODO unless
     --counterfactual-cmd is given and run) and a row to runs/history.csv (with COST: lines)
  6. prints a short summary ending in VERDICT: KEEP or VERDICT: REVERT - <reason>

It never edits code. Git is opt-in: with --git it refuses to start unless the only uncommitted files
are the ones named in --change (plus runs/, evaluation/ and docs/experiments.md); on KEEP it makes a
local commit named after the id; on REVERT it only prints the git restore command for the
participant to run after agreeing. It never pushes. Standard library only; never calls a model.
Exit 0 KEEP, 3 REVERT, 1 FAIL (crash, missing output), 2 usage or precondition errors.
"""

# quality: allow-file print_calls — CLI loop runner: the 6-line summary on stdout is its output
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from optlib import accuracy, append_history, floor_for, keep_rule, load_csv, load_noise, load_split, parse_cost  # noqa: E402
from rerun_diff import classify, diff  # noqa: E402

ALLOWED_DIRTY = ("runs/", "evaluation/", "docs/experiments.md")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag, kw in [("--id", {"required": True}), ("--hypothesis", {"required": True}),
                     ("--change", {"required": True, "help": "file::function - what changed"}),
                     ("--class", {"dest": "klass", "choices": ("A", "B"), "required": True}),
                     ("--baseline", {"required": True}), ("--run-cmd", {"required": True, "help": "uses {out}"}),
                     ("--labels", {"required": True}), ("--id-col", {"required": True}),
                     ("--field", {"action": "append", "required": True, "help": "first one decides the keep rule"}),
                     ("--json-field", {"action": "append", "default": []}), ("--split", {"required": True}),
                     ("--noise-floor", {"help": "runs/noise.json from noise_floor.py --json-out"}),
                     ("--ceiling-rows", {"default": ""}), ("--explain-broke", {"default": "",
                      "help": "comma ids of broken rows the hypothesis explains"}),
                     ("--fixes-defect", {"action": "store_true", "help": "contract/safety fix: KEEP at 1 row"}),
                     ("--counterfactual-cmd", {"help": "command that reproduces the baseline; uses {out}"}),
                     ("--contract", {"default": "docs/CONTRACT.md"}), ("--runs-dir", {"default": "runs"}),
                     ("--experiments", {"default": "docs/experiments.md"}), ("--history", {"default": "runs/history.csv"}),
                     ("--timeout", {"type": int, "default": 1800}), ("--git", {"action": "store_true"})]:
        ap.add_argument(flag, **kw)
    return ap


def changed_files(change: str) -> list[str]:
    head = change.split("::", 1)[0].split(" ", 1)[0].strip()
    return [p for p in head.split(",") if p]


def git_guard(files: list[str]) -> str:
    proc = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
    if proc.returncode != 0:
        return "not a git repository (git status failed)"
    dirty = [ln[3:].strip().strip('"') for ln in proc.stdout.splitlines() if ln.strip()]
    extra = [p for p in dirty if p not in files and not p.startswith(ALLOWED_DIRTY)]
    return f"tree has uncommitted files outside --change: {extra[:6]}" if extra else ""


def preconditions(a) -> str:
    if not Path(a.baseline).is_file():
        return f"baseline {a.baseline} not found: freeze one first (copy output.csv to runs/baseline_<HHMM>.csv)"
    out = Path(a.runs_dir) / f"{a.id}.csv"
    if out.exists() or out.resolve() == Path(a.baseline).resolve():
        return f"{out} exists: use a new experiment id (runs are never overwritten)"
    if not Path(a.split).is_file():
        return f"split {a.split} not found: run split_samples.py first"
    _, problem = load_split(a.split)
    if problem:
        return problem
    if not Path(a.contract).is_file():
        return f"contract {a.contract} not found: preflight cannot run, and it is never skipped"
    return git_guard(changed_files(a.change)) if a.git else ""


def run_command(cmd: str, out: Path, timeout: int) -> dict:
    start = time.monotonic()
    try:
        proc = subprocess.run(cmd.replace("{out}", str(out)), shell=True, capture_output=True, text=True, timeout=timeout)
        rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        rc, stdout, stderr = "timeout", str(exc.stdout or ""), f"timed out after {timeout}s"
    cost, tokens = parse_cost(stdout + "\n" + stderr)
    return {"rc": rc, "secs": round(time.monotonic() - start, 1), "tail": stderr.splitlines()[-30:],
            "cost": cost, "tokens": tokens, "ok": rc == 0 and out.is_file()}


def run_preflight(contract: str, out: Path) -> list[str]:
    proc = subprocess.run([sys.executable, "-I", str(HERE / "preflight.py"), "--contract", contract, str(out)],
                          capture_output=True, text=True, timeout=300)
    return [ln for ln in proc.stdout.splitlines() if ln.startswith("FAIL")]


def field_metrics(base: dict, cand: dict, gold: dict, split: dict, noise: dict | None, field: str, as_json: bool) -> dict:
    m = {"field": field}
    for part, ids in (("tune", split["tune"]), ("check", split["check"]), ("all", list(gold))):
        m[f"{part}_base"], m[f"{part}_n"] = accuracy(base, gold, field, ids, as_json)
        m[f"{part}_right"], _ = accuracy(cand, gold, field, ids, as_json)
    m["tune_gain"] = m["tune_right"] - m["tune_base"]
    m["check_delta"] = m["check_right"] - m["check_base"]
    m["tune_floor"] = floor_for(noise, field, split["tune"])
    m["check_floor"] = floor_for(noise, field, split["check"])
    m.update(classify(base, cand, gold, field))
    return m


def measure(a, split: dict, noise: dict | None, out: Path) -> dict:
    base, cand, gold = load_csv(a.baseline, a.id_col), load_csv(out, a.id_col), load_csv(a.labels, a.id_col)
    fields = [field_metrics(base, cand, gold, split, noise, f, f in a.json_field) for f in a.field]
    changed, _, _ = diff(base, cand, set())
    labelled = set(gold) & set(cand)
    unlabelled = set(cand) - set(gold)
    return {"fields": fields, "blast_sample": (len(set(changed) & labelled), len(labelled)),
            "blast_eval": (len(set(changed) & unlabelled), len(unlabelled))}


def counterfactual(a, out: Path) -> str:
    if not a.counterfactual_cmd:
        return "TODO: revert the change, re-run from cache, confirm the baseline comes back exactly"
    cf_out = out.with_name(f"{a.id}_cf.csv")
    res = run_command(a.counterfactual_cmd, cf_out, a.timeout)
    if not res["ok"]:
        return f"counterfactual command failed (exit {res['rc']})"
    base, cf = load_csv(a.baseline, a.id_col), load_csv(cf_out, a.id_col)
    n = sum(1 for i in base if any((base[i].get(f) or "") != (cf.get(i, {}).get(f) or "") for f in a.field))
    return "reverting restores the baseline exactly (0 rows differ)" if n == 0 else \
        f"reverting does NOT restore the baseline: {n} rows differ - the harness is not deterministic, fix that first"


def decide(a, run: dict, pre_fails: list[str], m: dict | None) -> tuple[str, str]:
    if not run["ok"]:
        return "FAIL", f"run command crashed (exit {run['rc']}) or wrote no output"
    if pre_fails:
        return "REVERT", f"contract FAIL in preflight: {pre_fails[0][:120]}"
    explained = {x.strip() for x in a.explain_broke.split(",") if x.strip()}
    broke = sorted({i for f in m["fields"] for i in f["BROKE"]} - explained)
    return keep_rule(m["fields"][0], m["fields"], broke, a.fixes_defect)


def fmt_field(f: dict) -> str:
    return (f"{f['field']}: tune {f['tune_right']}/{f['tune_n']} ({f['tune_gain']:+d}, floor {f['tune_floor']}) · "
            f"check {f['check_right']}/{f['check_n']} ({f['check_delta']:+d}, floor {f['check_floor']}) · "
            f"all {f['all_right']}/{f['all_n']}")


def record_text(a, run: dict, m: dict | None, verdict: str, reason: str, cf: str, noise: dict | None) -> str:
    now = dt.datetime.now().strftime("%H:%M")
    p = m["fields"][0] if m else None
    floor = f"noise floor tune {p['tune_floor']}, check {p['check_floor']} ({(noise or {}).get('mode', 'none')})" if p else "n/a"
    base = (f"tune {p['tune_base']}/{p['tune_n']} · check {p['check_base']}/{p['check_n']} · all {p['all_base']}/{p['all_n']}"
            if p else "n/a")
    ceiling = a.ceiling_rows or "not given"
    if m:
        fixed, broke, churn = (sum(len(f[k]) for f in m["fields"]) for k in ("FIXED", "BROKE", "CHURN"))
        result = (" | ".join(fmt_field(f) for f in m["fields"]) + f" · FIXED {fixed}, BROKE {broke}, CHURN {churn}")
        bs, be = m["blast_sample"], m["blast_eval"]
        blast = f"sample rows changed {bs[0]}/{bs[1]}, eval rows changed {be[0]}/{be[1]}"
    else:
        result, blast = f"run failed: exit {run['rc']}; stderr tail: {' / '.join(run['tail'][-3:])}", "n/a"
    lines = [f"### {a.id} — {now} — {a.hypothesis}", f"CHANGE:         {a.change} (Class {a.klass})",
             f"CLAIM:          {a.hypothesis}",
             f"METRIC:         {', '.join(a.field)} accuracy on tune/check ({a.split}), experiment.py",
             f"BASELINE:       {base} ({a.baseline}) · {floor}",
             f"CEILING:        {len([c for c in ceiling.split(',') if c]) if a.ceiling_rows else '?'} rows ({ceiling})",
             f"RESULT:         {result}", f"BLAST RADIUS:   {blast}", f"COUNTERFACTUAL: {cf}",
             f"VERDICT:        {verdict}" + (f" ({reason})" if verdict == "KEEP" else f" — {reason}")]
    return "\n".join(lines) + "\n"


def write_record(path: str, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("# Experiments\n\n", encoding="utf-8")
    with p.open("a", encoding="utf-8") as fh:
        fh.write("\n" + text)


def history_row(a, run: dict, m: dict | None, verdict: str, reason: str) -> dict:
    row = {"id": a.id, "time": dt.datetime.now().isoformat(timespec="seconds"), "kind": "experiment",
           "class": a.klass, "hypothesis": a.hypothesis, "cost_usd": run["cost"], "tokens": run["tokens"],
           "verdict": verdict, "reason": reason}
    if m:
        p = m["fields"][0]
        row.update({k: p[k] for k in ("field", "tune_right", "tune_n", "check_right", "check_n", "all_right", "all_n",
                                      "tune_gain", "check_delta")})
        row.update({"fixed": len(p["FIXED"]), "broke": len(p["BROKE"]), "churn": len(p["CHURN"]),
                    "blast_sample": m["blast_sample"][0], "blast_eval": m["blast_eval"][0],
                    "other_fields": "; ".join(fmt_field(f) for f in m["fields"][1:])})
    return row


def finish_git(a, verdict: str) -> None:
    files = changed_files(a.change)
    if verdict == "KEEP":
        subprocess.run(["git", "add", "--", *files, a.experiments], capture_output=True, text=True)
        proc = subprocess.run(["git", "commit", "-m", f"{a.id}: {a.hypothesis} [KEEP]"], capture_output=True, text=True)
        print(f"GIT: committed {a.id} locally" if proc.returncode == 0 else f"GIT: commit failed: {proc.stderr.strip()[:200]}")
    else:
        print(f"GIT: not reverted. After you agree, run: git restore -- {' '.join(files)}")


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    problem = preconditions(a)
    if problem:
        print(f"FAIL precondition: {problem}")
        return 2
    split, _ = load_split(a.split)
    noise = load_noise(a.noise_floor)
    if not noise:
        print("UNKNOWN noise: no --noise-floor; floors are 0, so any 1-row change looks like evidence")
    elif noise.get("mode") != "live":
        print(f"UNKNOWN noise: floor measured in mode {noise.get('mode')!r}; it proves code determinism, not model stability")
    out = Path(a.runs_dir) / f"{a.id}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    run = run_command(a.run_cmd, out, a.timeout)
    pre_fails = run_preflight(a.contract, out) if run["ok"] else []
    try:
        m = measure(a, split, noise, out) if run["ok"] else None
    except (OSError, ValueError, KeyError) as exc:
        run["ok"], run["rc"] = False, f"unreadable output ({exc})"
        m = None
    verdict, reason = decide(a, run, pre_fails, m)
    cf = counterfactual(a, out) if run["ok"] else "n/a (run failed)"
    write_record(a.experiments, record_text(a, run, m, verdict, reason, cf, noise))
    append_history(a.history, history_row(a, run, m, verdict, reason))
    print_summary(a, run, pre_fails, m, verdict, reason)
    if a.git:
        finish_git(a, verdict)
    return {"KEEP": 0, "REVERT": 3}.get(verdict, 1)


def print_summary(a, run: dict, pre_fails: list[str], m: dict | None, verdict: str, reason: str) -> None:
    cost = f"${run['cost']:.4f}" if run["cost"] is not None else "n/a"
    print(f"{a.id} [Class {a.klass}] {a.hypothesis}")
    pre = f"FAIL {len(pre_fails)}" if pre_fails else ("PASS" if run["ok"] else "not run")
    print(f"run: exit {run['rc']} in {run['secs']}s · preflight {pre}")
    if m:
        print(" | ".join(fmt_field(f) for f in m["fields"]))
        p = m["fields"][0]
        print(f"diff: FIXED {len(p['FIXED'])} BROKE {len(p['BROKE'])} CHURN {len(p['CHURN'])} · blast radius "
              f"{m['blast_sample'][0]}/{m['blast_sample'][1]} sample, {m['blast_eval'][0]}/{m['blast_eval'][1]} eval")
    else:
        print("scores: not computed (run failed)")
        print("stderr tail: " + (" / ".join(run["tail"][-3:]) or "(empty)"))
    print(f"cost: {cost}" + (f", {run['tokens']} tokens" if run["tokens"] else "") + f" · record appended to {a.experiments}")
    print(f"VERDICT: {verdict}" + (f" — {reason}" if verdict != "KEEP" else ""))


if __name__ == "__main__":
    sys.exit(main())
