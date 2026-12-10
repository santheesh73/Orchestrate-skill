#!/usr/bin/env python3
"""Summarise the session's improvement loop from runs/history.csv (experiment.py, prompt_ab.py).

  history.py runs/history.csv [--markdown [evaluation/iteration-summary.md]]

Prints: experiments tried, kept and reverted; tune/check/all accuracy per experiment with the
best-so-far; an ASCII sparkline of check accuracy; total cost; the top 3 kept changes by tune gain;
and the top 3 rejected ideas with the number that killed each.

--markdown writes the same story as prose plus a table, labelled MEASURED, for the code judge and
for the interview ("9 changes, 4 kept, 21->28/32, check held at 10/11"). Numbers come only from
the CSV; nothing is estimated. Standard library only.
Exit 0 on success, 1 when the history has no experiment rows (UNKNOWN), 2 on usage errors.
"""

# quality: allow-file print_calls — CLI report: stdout is the session summary the participant reads
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

BARS = "_.:-=+*#"  # ASCII on purpose: Windows consoles default to cp1252


def num(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def sparkline(values: list[float]) -> str:
    return "".join(BARS[min(len(BARS) - 1, int(v * (len(BARS) - 1) + 0.5))] for v in values)


def summarise(rows: list[dict]) -> dict:
    exps = [r for r in rows if r.get("kind") == "experiment" and r.get("all_n")]
    verdicts = [r.get("verdict", "") for r in rows]
    kept = [r for r in exps if r["verdict"] == "KEEP"]
    first = exps[0] if exps else None
    start_all = num(first["all_right"]) - num(first["tune_gain"]) - num(first["check_delta"]) if first else 0
    start_check = num(first["check_right"]) - num(first["check_delta"]) if first else 0
    last = kept[-1] if kept else None
    best, best_so_far = -1.0, []
    for r in exps:
        if r["verdict"] == "KEEP":
            best = max(best, num(r["all_right"]))
        best_so_far.append(best if best >= 0 else start_all)
    rejected = [r for r in rows if r.get("verdict") in ("REVERT", "FAIL", "STOPPED")]
    return {"rows": rows, "exps": exps, "kept": kept, "n": len(rows), "n_keep": verdicts.count("KEEP"),
            "n_revert": verdicts.count("REVERT"), "n_other": len(rows) - verdicts.count("KEEP") - verdicts.count("REVERT"),
            "start_all": start_all, "start_check": start_check, "last": last, "best_so_far": best_so_far,
            "cost": sum(num(r.get("cost_usd")) for r in rows),
            "top_kept": sorted(kept, key=lambda r: -num(r["tune_gain"]))[:3], "top_rejected": rejected[:3],
            "spark": sparkline([num(r["check_right"]) / max(1.0, num(r["check_n"])) for r in exps])}


def headline(s: dict) -> str:
    if not s["exps"]:
        return f"{s['n']} comparisons, {s['n_keep']} kept"
    first, last = s["exps"][0], s["last"]
    field, n = first["field"], int(num(first["all_n"]))
    end_all = int(num(last["all_right"])) if last else int(s["start_all"])
    end_check = f"{int(num(last['check_right']))}/{int(num(last['check_n']))}" if last else \
        f"{int(s['start_check'])}/{int(num(first['check_n']))}"
    return (f"{s['n']} changes tried, {s['n_keep']} kept, {s['n_revert']} reverted; {field} {int(s['start_all'])}->{end_all}/{n} "
            f"on the labelled sample, check held at {end_check}")


def print_report(s: dict) -> None:
    print(f"PASS summary: {headline(s)} (MEASURED)")
    for r, best in zip(s["exps"], s["best_so_far"], strict=True):
        print(f"  {r['id']:>6} {r['verdict']:<6} tune {r['tune_right']}/{r['tune_n']} check {r['check_right']}/{r['check_n']} "
              f"all {r['all_right']}/{r['all_n']} best-so-far {int(best)}")
    print(f"PASS check sparkline: {s['spark'] or '(none)'}")
    print(f"PASS cost: ${s['cost']:.4f}")
    for r in s["top_kept"]:
        print(f"PASS kept: {r['id']} {r['hypothesis']} (tune {num(r['tune_gain']):+g})")
    for r in s["top_rejected"]:
        print(f"PASS rejected: {r['id']} {r['hypothesis']} — {r['reason']}")


def markdown(s: dict) -> str:
    lines = ["# Iteration summary (MEASURED)", "",
             f"{headline(s)}. Every change was measured with `experiment.py` on a fixed tune/check split of the "
             "labelled sample rows and kept only if its tune gain beat the noise floor, the check part did not drop, "
             f"and no correct row broke. Total model cost of the loop: ${s['cost']:.4f}.", ""]
    if s["top_kept"]:
        kept = "; ".join(f"{r['id']} {r['hypothesis']} (tune {num(r['tune_gain']):+g})" for r in s["top_kept"])
        lines.append("Kept: " + kept + ".")
    if s["top_rejected"]:
        lines.append("Rejected: " + "; ".join(f"{r['id']} {r['hypothesis']} ({r['reason']})" for r in s["top_rejected"]) + ".")
    lines += ["", "| id | class | hypothesis | tune | check | all | verdict |", "|---|---|---|---|---|---|---|"]
    for r in s["rows"]:
        g = r.get
        lines.append(f"| {r['id']} | {g('class', '')} | {g('hypothesis', '')} | {g('tune_right', '')}/{g('tune_n', '')} | "
                     f"{g('check_right', '')}/{g('check_n', '')} | {g('all_right', '')}/{g('all_n', '')} | {g('verdict', '')} |")
    lines += ["", "Sample accuracy is not the hidden-set score; the hidden set is larger and may differ.", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("history", nargs="?", default="runs/history.csv")
    ap.add_argument("--markdown", nargs="?", const="evaluation/iteration-summary.md", help="write the Markdown summary")
    a = ap.parse_args(argv)
    try:
        with open(a.history, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    except OSError as exc:
        print(f"FAIL read: {exc}")
        return 2
    if not rows:
        print("UNKNOWN history: no rows yet; run experiment.py first")
        return 1
    s = summarise(rows)
    print_report(s)
    if a.markdown:
        Path(a.markdown).parent.mkdir(parents=True, exist_ok=True)
        Path(a.markdown).write_text(markdown(s), encoding="utf-8")
        print(f"PASS markdown: {a.markdown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
