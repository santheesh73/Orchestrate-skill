#!/usr/bin/env python3
"""A/B test two variants of a model-side (Class B) change on the same rows, with repeats.

  prompt_ab.py --a-name v3 --b-name v4 \
    --run-cmd-a "PROMPT_VERSION=v3 python code/main.py --no-cache --ids {ids_file} --out {out}" \
    --run-cmd-b "PROMPT_VERSION=v4 python code/main.py --no-cache --ids {ids_file} --out {out}" \
    --labels dataset/sample_output.csv --id-col id --field decision --split runs/split.json \
    [--rows tune|check|ids.txt] [--repeats 2] --noise-floor runs/noise.json \
    [--est-cost-per-row 0.004] [--max-cost 2.00] --yes

Prompt wording, tool descriptions, few-shot examples, model tier and reasoning effort are the
most expensive changes and the easiest to fool yourself with: one live run of each proves little.
This runs A and B interleaved (A1, B1, A2, B2, ...) on the SAME rows, live, --repeats times each.
{out} is replaced per run; {ids_file} (also env ORCH_ROW_IDS_FILE) lists the row ids, one per line.

Reports per variant: accuracy mean and min-max across repeats, ids that flip between repeats
(stability), the paired per-row difference (wins/losses), and cost/tokens from COST: lines.
Verdict: B is better only if B's worst repeat beats A's best by more than the noise floor of those
rows, or B's paired wins outnumber its losses by more than the floor (and the same test the other
way for A). Otherwise "no evidence": keep the cheaper or simpler variant. A variant whose flips
exceed the floor is flagged UNSTABLE.

Cost guard: with --est-cost-per-row it prints the estimate first; --max-cost refuses an estimate
over budget and stops between runs once the COST: total reaches it. Nothing runs without --yes.
Writes runs/ab_<A>_vs_<B>.json and a row in runs/history.csv. Never calls a model itself.
Exit 0 when the comparison completed (any verdict), 1 FAIL (a run crashed), 2 usage or budget
refusal, 3 not confirmed (no --yes).
"""

# quality: allow-file print_calls — CLI A/B runner: the per-variant table on stdout is its output
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from experiment import run_command  # noqa: E402
from optlib import append_history, canonical, floor_for, load_csv, load_noise, load_split  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--a-name", default="A")
    ap.add_argument("--b-name", default="B")
    ap.add_argument("--run-cmd-a", required=True, help="command for variant A; uses {out} and {ids_file}")
    ap.add_argument("--run-cmd-b", required=True, help="command for variant B; uses {out} and {ids_file}")
    ap.add_argument("--labels", required=True)
    ap.add_argument("--id-col", required=True)
    ap.add_argument("--field", required=True)
    ap.add_argument("--json-field", action="store_true", help="compare --field as parsed JSON")
    ap.add_argument("--rows", default="tune", help="tune, check, or a file of ids (default tune)")
    ap.add_argument("--split", help="runs/split.json (needed for --rows tune|check)")
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--noise-floor", help="runs/noise.json")
    ap.add_argument("--est-cost-per-row", type=float)
    ap.add_argument("--max-cost", type=float)
    ap.add_argument("--yes", action="store_true", help="confirm the live runs (and their cost)")
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--history", default="runs/history.csv")
    ap.add_argument("--timeout", type=int, default=3600)
    return ap


def select_rows(a, gold: dict) -> tuple[list[str], str]:
    if a.rows in ("tune", "check"):
        if not a.split:
            return [], "--rows tune|check needs --split"
        split, problem = load_split(a.split)
        if problem:
            return [], problem
        return sorted(set(split[a.rows]) & set(gold)), ""
    path = Path(a.rows)
    if not path.is_file():
        return [], f"--rows {a.rows}: not tune, check or an ids file"
    return sorted({ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()} & set(gold)), ""


def budget_gate(a, n_rows: int) -> tuple[int, str]:
    runs = 2 * a.repeats
    if a.est_cost_per_row is not None:
        est = a.est_cost_per_row * n_rows * runs
        print(f"ESTIMATE: {n_rows} rows x {runs} runs x ${a.est_cost_per_row} = ${est:.4f}"
              + (f" (budget ${a.max_cost})" if a.max_cost is not None else ""))
        if a.max_cost is not None and est > a.max_cost:
            return 2, f"estimate ${est:.4f} is over --max-cost ${a.max_cost}; nothing run"
    if not a.yes:
        return 3, f"{runs} live runs not started: re-run with --yes to confirm"
    return 0, ""


def run_all(a, ids_file: Path, costs: dict) -> tuple[dict, float, str]:
    """Interleave A and B. Returns ({name: [output paths]}, cost spent, stop reason or ''); fills costs per variant."""
    outs: dict[str, list[Path]] = {a.a_name: [], a.b_name: []}
    spent, os.environ["ORCH_ROW_IDS_FILE"] = 0.0, str(ids_file)
    for rep in range(1, a.repeats + 1):
        for name, cmd in ((a.a_name, a.run_cmd_a), (a.b_name, a.run_cmd_b)):
            if a.max_cost is not None and spent >= a.max_cost:
                return outs, spent, f"STOPPED: budget ${a.max_cost} reached after ${spent:.4f}"
            out = Path(a.runs_dir) / f"ab_{name}_r{rep}.csv"
            res = run_command(cmd.replace("{ids_file}", str(ids_file)), out, a.timeout)
            spent += res["cost"] or 0.0
            if res["cost"] is not None:
                costs[name] = (costs.get(name) or 0.0) + res["cost"]
            if not res["ok"]:
                return outs, spent, f"FAIL: variant {name} run {rep} crashed (exit {res['rc']}): {' / '.join(res['tail'][-2:])}"
            outs[name].append(out)
    return outs, spent, ""


def variant_stats(paths: list[Path], gold: dict, ids: list[str], a) -> dict:
    runs = [load_csv(p, a.id_col) for p in paths]
    hits = [[canonical(r.get(i, {}).get(a.field), a.json_field) == canonical(gold[i].get(a.field), a.json_field)
             for i in ids] for r in runs]
    accs = [sum(h) for h in hits]
    flips = [i for i in ids if len({canonical(r.get(i, {}).get(a.field), a.json_field) for r in runs}) > 1]
    rate = {i: sum(h[k] for h in hits) / len(hits) for k, i in enumerate(ids)}
    return {"accs": accs, "mean": round(sum(accs) / len(accs), 2), "min": min(accs), "max": max(accs),
            "flips": flips, "rate": rate}


def verdict(sa: dict, sb: dict, ids: list[str], floor: int, names: tuple[str, str], costs: dict) -> tuple[str, str, dict]:
    """Returns (history verdict KEEP=adopt B / REVERT=stay with A or the cheaper one, reason, paired counts)."""
    wins = sum(1 for i in ids if sb["rate"][i] > sa["rate"][i])
    losses = sum(1 for i in ids if sb["rate"][i] < sa["rate"][i])
    paired = {"b_wins": wins, "b_losses": losses}
    a, b = names
    if sb["min"] - sa["max"] > floor or wins - losses > floor:
        why = f"worst {b} {sb['min']} vs best {a} {sa['max']}, paired {wins}-{losses}, floor {floor}"
        return "KEEP", f"ADOPT {b}: {b} better: {why}", paired
    if sa["min"] - sb["max"] > floor or losses - wins > floor:
        return "REVERT", f"KEEP {a}: {a} better (paired {wins}-{losses} for {b}, floor {floor})", paired
    cheaper = min(names, key=lambda n: costs.get(n) or 0.0) if any(v is not None for v in costs.values()) else a
    return "REVERT", f"NO EVIDENCE (paired {wins}-{losses}, floor {floor}): keep the cheaper/simpler variant, {cheaper}", paired


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    if a.repeats < 1:
        print("FAIL usage: --repeats must be at least 1")
        return 2
    gold = load_csv(a.labels, a.id_col)
    ids, problem = select_rows(a, gold)
    if problem or not ids:
        print(f"FAIL usage: {problem or 'no labelled rows selected'}")
        return 2
    code, why = budget_gate(a, len(ids))
    if code:
        print(("UNKNOWN not run: " if code == 3 else "FAIL budget: ") + why)
        return code
    Path(a.runs_dir).mkdir(parents=True, exist_ok=True)
    ids_file = Path(a.runs_dir) / f"ab_{a.a_name}_vs_{a.b_name}_ids.txt"
    ids_file.write_text("\n".join(ids) + "\n", encoding="utf-8")
    costs: dict = {a.a_name: None, a.b_name: None}
    outs, spent, stop = run_all(a, ids_file, costs)
    if stop:
        print(stop)
        append_history(a.history, {"id": f"AB:{a.a_name}-vs-{a.b_name}", "time": dt.datetime.now().isoformat(timespec="seconds"),
                                   "kind": "ab", "class": "B", "cost_usd": round(spent, 6),
                                   "verdict": "FAIL" if stop.startswith("FAIL") else "STOPPED", "reason": stop})
        return 1 if stop.startswith("FAIL") else 2
    return report(a, gold, ids, outs, spent, costs)


def report(a, gold: dict, ids: list[str], outs: dict, spent: float, costs: dict) -> int:
    noise = load_noise(a.noise_floor)
    floor = floor_for(noise, a.field, ids)
    if not noise:
        print("UNKNOWN noise: no --noise-floor; floor 0")
    sa, sb = (variant_stats(outs[n], gold, ids, a) for n in (a.a_name, a.b_name))
    verdict_s, reason, paired = verdict(sa, sb, ids, floor, (a.a_name, a.b_name), costs)
    for name, s in ((a.a_name, sa), (a.b_name, sb)):
        unstable = " UNSTABLE" if len(s["flips"]) > floor else ""
        print(f"PASS {name}: {a.field} {s['mean']}/{len(ids)} mean, min {s['min']} max {s['max']} over {a.repeats} runs; "
              f"{len(s['flips'])} rows flip between repeats{unstable} {s['flips'][:6]}")
    print(f"PASS paired: {a.b_name} wins {paired['b_wins']}, loses {paired['b_losses']} of {len(ids)} rows (floor {floor})")
    print(f"PASS cost: ${spent:.4f} total; per variant {costs}")
    result = {"a": a.a_name, "b": a.b_name, "field": a.field, "rows": ids, "repeats": a.repeats, "floor": floor,
              "a_stats": {k: v for k, v in sa.items() if k != "rate"}, "b_stats": {k: v for k, v in sb.items() if k != "rate"},
              "paired": paired, "cost_usd": round(spent, 6), "verdict": verdict_s, "reason": reason}
    out = Path(a.runs_dir) / f"ab_{a.a_name}_vs_{a.b_name}.json"
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    append_history(a.history, {"id": f"AB:{a.a_name}-vs-{a.b_name}", "time": dt.datetime.now().isoformat(timespec="seconds"),
                               "kind": "ab", "class": "B", "hypothesis": f"{a.b_name} beats {a.a_name}", "field": a.field,
                               "all_right": sb["mean"], "all_n": len(ids), "tune_gain": round(sb["mean"] - sa["mean"], 2),
                               "cost_usd": round(spent, 6), "verdict": verdict_s, "reason": reason})
    print(f"PASS json: {out}")
    print(f"VERDICT: {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
