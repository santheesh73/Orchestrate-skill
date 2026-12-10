#!/usr/bin/env python3
"""Measure the noise floor: how many labels flip across repeated cold runs.

  noise_floor.py run1.csv run2.csv [run3.csv ...] --id-col id --field decision

Run the same code on the same ~30 rows two or more times with the cache OFF,
then pass the CSVs here. For each --field it counts ids whose value is not the
same in every run. That count is the noise floor: a change whose effect is not
larger than it is not evidence.

Output: flips per field, flip rate, flipping ids, and a NOISE_FLOOR line to copy
into docs/experiments.md (label MEASURED, with the run count and row count).
--json-out runs/noise.json also writes the flipping ids per field, rows tested, run count, date and
--mode (cached|live). experiment.py and prompt_ab.py read it to get the floor inside each split part.
A floor measured from a cache proves the code is deterministic, not that the model is stable.

Exit 1 when fewer than two files or ids differ across runs (UNKNOWN otherwise
hides a broken comparison). Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

csv.field_size_limit(16 * 1024 * 1024)  # BOUND: allow long free-text cells (16 MB)


def load(path: str, id_col: str) -> dict[str, dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return {(r.get(id_col) or "").strip(): r for r in csv.DictReader(fh)}


def flips(runs: list[dict], field: str) -> list[str]:
    ids = set(runs[0])
    return sorted(i for i in ids if len({(r[i].get(field) or "").strip() for r in runs}) > 1)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", help="two or more output CSVs from repeated cold runs")
    ap.add_argument("--id-col", required=True)
    ap.add_argument("--field", action="append", required=True, help="field to compare (repeatable)")
    ap.add_argument("--json-out", help="write runs/noise.json for experiment.py / prompt_ab.py")
    ap.add_argument("--mode", choices=("cached", "live", "unknown"), default="unknown",
                    help="were the runs live model calls or cache replays? (default unknown)")
    a = ap.parse_args(argv)
    if len(a.runs) < 2:
        print("FAIL runs: need at least two CSVs")
        return 1
    try:
        runs = [load(p, a.id_col) for p in a.runs]
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        print(f"FAIL read: {exc}")
        return 1
    id_sets = [set(r) for r in runs]
    if any(s != id_sets[0] for s in id_sets):
        print("FAIL ids: runs cover different ids; compare the same rows")
        return 1
    n = len(id_sets[0]) or 1
    worst = 0
    record = {"fields": {}, "rows": len(id_sets[0]), "runs": len(runs), "mode": a.mode,
              "date": dt.datetime.now().isoformat(timespec="seconds"), "files": a.runs}
    for f in a.field:
        if runs[0] and f not in next(iter(runs[0].values())):
            print(f"FAIL field.{f}: column not found")
            return 1
        ids = flips(runs, f)
        worst = max(worst, len(ids))
        record["fields"][f] = {"flips": len(ids), "flipping_ids": ids}
        print(f"PASS field.{f}: {len(ids)}/{n} ids flipped ({100 * len(ids) / n:.1f}%) {ids[:10]}")
    print(f"NOISE_FLOOR: {worst}/{n} rows (MEASURED, {len(runs)} cold runs) -- "
          f"a change must move more rows than this to count as evidence")
    if a.json_out:
        Path(a.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json_out).write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        print(f"PASS json_out: {a.json_out} (mode {a.mode})")
    if a.mode != "live":
        print(f"UNKNOWN mode: {a.mode} runs measure code determinism, not model stability; re-measure live before "
              "trusting small gains")
    return 0


if __name__ == "__main__":
    sys.exit(main())
