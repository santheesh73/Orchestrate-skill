#!/usr/bin/env python3
"""Score an output CSV against sample labels: accuracy per field + confusion.

  score_sample.py output.csv dataset/sample_output.csv --id-col id --field decision --field risk

Rows are joined on --id-col. For each --field: exact-match accuracy over the
labelled ids your output covers, the top confusions (gold -> predicted), and
missing ids (labelled but absent from the output: counted wrong, never skipped).
--normalize lowercases/strips before comparing (state that you used it).
--json-field F compares field F as parsed JSON (object key order and whitespace
ignored, array order kept), the way the October grader read steps_json.
--split runs/split.json --part tune|check|all scores one part of the split_samples.py split
(default all: unchanged behaviour).
--wrong-out FILE writes every mismatched row (id, field, gold, predicted) for
the change record and for interview_drill.py --worst.

Prints MEASURED numbers on the sample only. Sample accuracy is not the hidden
score: the hidden set is larger and may shift. Exit 1 when any labelled id is
missing from the output or a field is absent; 0 otherwise (low accuracy is a
finding, not a crash). Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter

csv.field_size_limit(16 * 1024 * 1024)  # BOUND: allow long free-text cells (16 MB)


def load(path: str, id_col: str) -> dict[str, dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return {(r.get(id_col) or "").strip(): r for r in csv.DictReader(fh)}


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


def canonical_json(value: str | None) -> str | None:
    """Parse a JSON cell and re-dump with sorted keys; unparseable text is returned unchanged."""
    if value is None:
        return None
    try:
        return json.dumps(json.loads(value), sort_keys=True, separators=(",", ":"))
    except json.JSONDecodeError:
        return value


def short(value, limit: int = 60) -> str:
    text = repr(value)
    return text if len(text) <= limit else text[: limit - 3] + "..."


# quality: allow complexity — per-field scoring with JSON and confusion options; tested
def score(pred: dict, gold: dict, fields: list[str], normalize: bool,
          json_fields: tuple = ()) -> tuple[list[tuple], list[dict]]:
    out: list[tuple] = []
    wrong: list[dict] = []
    missing = sorted(set(gold) - set(pred))
    out.append(("FAIL" if missing else "PASS", "coverage",
                f"{len(missing)} labelled ids missing from output: {missing[:5]}" if missing
                else f"all {len(gold)} labelled ids present"))
    norm = (lambda s: (s or "").strip().lower()) if normalize else (lambda s: (s or "").strip())
    for f in fields:
        if gold and f not in next(iter(gold.values())):
            out.append(("FAIL", f"field.{f}", "not a column in the labels file"))
            continue
        confusion: Counter = Counter()
        right = 0
        for i, g in gold.items():
            p = pred.get(i, {}).get(f) if i in pred else None
            want = g.get(f)
            if f in json_fields:
                p, want = canonical_json(p), canonical_json(want)
            if p is not None and norm(p) == norm(want):
                right += 1
            else:
                confusion[(g.get(f), "<missing>" if p is None else p)] += 1
                wrong.append({"id": i, "field": f, "gold": g.get(f), "predicted": p if p is not None else ""})
        n = len(gold) or 1
        top = "; ".join(f"{short(gv)}->{short(pv)} x{c}" for (gv, pv), c in confusion.most_common(5))
        out.append(("PASS", f"field.{f}", f"accuracy {right}/{len(gold)} = {100 * right / n:.1f}% (MEASURED, sample)"
                    + (f"; top confusions: {top}" if top else "")))
    return out, wrong


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("output", help="your output CSV")
    ap.add_argument("labels", help="sample labels CSV")
    ap.add_argument("--id-col", required=True)
    ap.add_argument("--field", action="append", required=True, help="field to score (repeatable)")
    ap.add_argument("--normalize", action="store_true", help="compare case/space-insensitively")
    ap.add_argument("--json-field", action="append", default=[], help="field compared as parsed JSON (repeatable)")
    ap.add_argument("--wrong-out", help="write mismatched rows to this CSV")
    ap.add_argument("--split", help="runs/split.json from split_samples.py")
    ap.add_argument("--part", choices=("tune", "check", "all"), default="all", help="split part to score (default all)")
    a = ap.parse_args(argv)
    try:
        pred, gold = load(a.output, a.id_col), load(a.labels, a.id_col)
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        print(f"FAIL read: {exc}")
        return 1
    (gold,), split_line = apply_split(a.split, a.part, gold)
    if split_line and split_line[0] == "FAIL":
        print(f"FAIL split: {split_line[2]}")
        return 1
    results, wrong = score(pred, gold, a.field, a.normalize, tuple(a.json_field))
    if split_line:
        results.insert(0, split_line)
    for status, name, detail in results:
        print(f"{status} {name}: {detail}")
    if a.wrong_out:
        with open(a.wrong_out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["id", "field", "gold", "predicted"])
            w.writeheader()
            w.writerows(wrong)
        print(f"PASS wrong_out: {len(wrong)} mismatches written to {a.wrong_out}")
    fails = sum(r[0] == "FAIL" for r in results)
    print(f"SUMMARY: {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
