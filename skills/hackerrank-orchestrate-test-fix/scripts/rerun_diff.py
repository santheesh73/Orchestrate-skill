#!/usr/bin/env python3
"""Row-level diff of two output CSVs (baseline vs candidate) with blast radius.

  rerun_diff.py baseline.csv candidate.csv --id-col id [--labels sample_output.csv --field decision]

Reports which ids changed, per column, and the share of rows touched (the blast
radius of the change). With --labels and --field it splits the changed labelled
rows into FIXED (wrong -> right), BROKE (right -> wrong) and CHURN (wrong ->
different wrong), which is what the change record's RESULT line needs.
--split runs/split.json --part tune|check|all restricts the diff to one split part (default all).
--ignore COL skips columns such as timestamps or free text.
--max-broke N (default 0) makes the run FAIL when more than N correct rows broke:
the keep/revert rule from the change record.

Exit 1 on FAIL (ids differ between files, or BROKE > --max-broke), else 0.
Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys

csv.field_size_limit(16 * 1024 * 1024)  # BOUND: allow long free-text cells (16 MB)


def load(path: str, id_col: str) -> dict[str, dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return {(r.get(id_col) or "").strip(): r for r in csv.DictReader(fh)}


def diff(a: dict, b: dict, ignore: set[str]) -> tuple[dict[str, list[str]], list[str], list[str]]:
    only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    changed: dict[str, list[str]] = {}
    for i in sorted(set(a) & set(b)):
        cols = [c for c in a[i] if c not in ignore and (a[i].get(c) or "") != (b[i].get(c) or "")]
        if cols:
            changed[i] = cols
    return changed, only_a, only_b


def apply_split(split_path: str | None, part: str, *tables: dict) -> tuple[list[dict], tuple | None]:
    """Restrict every table to the ids of one split part. Returns (tables, result line or None)."""
    if not split_path:
        return list(tables), None
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from optlib import load_split, part_ids
    split, problem = load_split(split_path)
    if problem:
        return list(tables), ("FAIL", "split", problem)
    keep = part_ids(split, part, set().union(*tables))
    kept = [{i: r for i, r in t.items() if i in keep} for t in tables]
    return kept, ("PASS", "split", f"part {part}: {len(keep)} ids ({split_path})")


def classify(a: dict, b: dict, gold: dict, field: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"FIXED": [], "BROKE": [], "CHURN": []}
    for i, g in gold.items():
        if i not in a or i not in b:
            continue
        before, after, want = a[i].get(field), b[i].get(field), g.get(field)
        if before == after:
            continue
        if after == want:
            out["FIXED"].append(i)
        elif before == want:
            out["BROKE"].append(i)
        else:
            out["CHURN"].append(i)
    return out


# quality: allow complexity — CLI main prints FIXED/BROKE/CHURN and the keep rule in report order; pre-5.3 script pinned by tests
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("baseline")
    ap.add_argument("candidate")
    ap.add_argument("--id-col", required=True)
    ap.add_argument("--ignore", action="append", default=[], help="column to ignore (repeatable)")
    ap.add_argument("--labels", help="sample labels CSV for FIXED/BROKE/CHURN")
    ap.add_argument("--field", help="labelled field to classify (with --labels)")
    ap.add_argument("--max-broke", type=int, default=0, help="FAIL when more correct rows break (default 0)")
    ap.add_argument("--show", type=int, default=8, help="example ids per line")
    ap.add_argument("--split", help="runs/split.json from split_samples.py")
    ap.add_argument("--part", choices=("tune", "check", "all"), default="all", help="split part to diff (default all)")
    a = ap.parse_args(argv)
    if bool(a.labels) != bool(a.field):
        ap.error("--labels and --field go together")
    try:
        A, B = load(a.baseline, a.id_col), load(a.candidate, a.id_col)
        gold = load(a.labels, a.id_col) if a.labels else {}
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        print(f"FAIL read: {exc}")
        return 1
    (A, B), split_line = apply_split(a.split, a.part, A, B)
    if gold and split_line:
        gold = {i: g for i, g in gold.items() if i in A or i in B}
    if split_line and split_line[0] == "FAIL":
        print(f"FAIL split: {split_line[2]}")
        return 1
    changed, only_a, only_b = diff(A, B, set(a.ignore))
    results: list[tuple] = [split_line] if split_line else []
    results.append(("FAIL", "ids", f"only in baseline {only_a[:a.show]}, only in candidate {only_b[:a.show]}")
                   if only_a or only_b else ("PASS", "ids", f"same {len(A)} ids"))
    n = len(set(A) & set(B)) or 1
    results.append(("PASS", "blast_radius", f"{len(changed)}/{n} rows changed ({100 * len(changed) / n:.1f}%)"))
    per_col: dict[str, list[str]] = {}
    for i, cols in changed.items():
        for c in cols:
            per_col.setdefault(c, []).append(i)
    for c, ids in sorted(per_col.items(), key=lambda kv: -len(kv[1])):
        results.append(("PASS", f"column.{c}", f"{len(ids)} rows, e.g. {ids[:a.show]}"))
    if gold:
        cls = classify(A, B, gold, a.field)
        for k in ("FIXED", "BROKE", "CHURN"):
            results.append(("PASS", f"labels.{k}", f"{len(cls[k])} {cls[k][:a.show]}"))
        ok = len(cls["BROKE"]) <= a.max_broke
        results.append(("PASS" if ok else "FAIL", "keep_rule",
                        f"BROKE={len(cls['BROKE'])} <= {a.max_broke}" if ok
                        else f"BROKE={len(cls['BROKE'])} > {a.max_broke}: revert or explain each broken row"))
    else:
        results.append(("UNKNOWN", "keep_rule", "no --labels: FIXED/BROKE not computed"))
    for status, name, detail in results:
        print(f"{status} {name}: {detail}")
    fails = sum(r[0] == "FAIL" for r in results)
    print(f"SUMMARY: {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
