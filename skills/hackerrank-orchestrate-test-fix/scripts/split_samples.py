#!/usr/bin/env python3
"""Split the labelled sample rows into TUNE and CHECK (a holdout guard against overfitting).

  split_samples.py dataset/sample.csv dataset/sample_output.csv --id-col id [--check-frac 0.33]
                   [--seed 7] [--stratify <label field>] [--out runs/split.json] [--force]

Tune rows are the ones you look at while changing prompts and rules. Check rows are only scored,
never studied: a change that gains on tune but drops on check is overfitting and gets REVERT.

Writes runs/split.json: tune ids, check ids, seed, check fraction, the input paths and a SHA-256
of both input files. The same inputs and seed always give the same split. With --stratify, each
label keeps its share in both parts; labels with fewer than 3 rows all go to tune, with a warning.

Refuses to overwrite an existing split unless --force: re-splitting mid-session invalidates every
comparison made so far (baselines, noise floor per part, history). Standard library only.
Exit 0 on success, 1 when no labelled id is found in the input (UNKNOWN), 2 on usage errors.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from optlib import inputs_hash, load_csv  # noqa: E402

RARE = 3


def choose_check(ids: list[str], labels: dict, stratify: str | None, frac: float, seed: int) -> tuple[list, list]:
    """Return (check ids, warnings). Deterministic: sorted ids, shuffled by a seeded generator."""
    rng = random.Random(seed)
    if not stratify:
        pool = sorted(ids)
        rng.shuffle(pool)
        return sorted(pool[: round(len(pool) * frac)]), []
    groups: dict[str, list[str]] = {}
    for i in sorted(ids):
        groups.setdefault((labels[i].get(stratify) or "").strip(), []).append(i)
    check, warnings = [], []
    for label in sorted(groups):
        members = groups[label]
        if len(members) < RARE:
            warnings.append(f"label {label!r} has {len(members)} rows (< {RARE}): all kept in tune")
            continue
        rng.shuffle(members)
        check += members[: max(1, round(len(members) * frac))]
    return sorted(check), warnings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="sample input CSV")
    ap.add_argument("labels", help="sample labels CSV")
    ap.add_argument("--id-col", required=True)
    ap.add_argument("--check-frac", type=float, default=0.33, help="share of labelled rows held out (default 0.33)")
    ap.add_argument("--seed", type=int, default=7, help="random seed (default 7); record it")
    ap.add_argument("--stratify", help="label field whose proportions both parts keep")
    ap.add_argument("--out", default="runs/split.json")
    ap.add_argument("--force", action="store_true", help="replace an existing split (invalidates comparisons)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists() and not a.force:
        print(f"FAIL split: {out} exists. Re-splitting mid-session invalidates every comparison; pass --force only "
              "if you will re-measure the baseline and the noise floor.")
        return 2
    if not 0 < a.check_frac < 1:
        print("FAIL usage: --check-frac must be between 0 and 1")
        return 2
    try:
        inputs, labels = load_csv(a.input, a.id_col), load_csv(a.labels, a.id_col)
    except (OSError, ValueError) as exc:
        print(f"FAIL read: {exc}")
        return 2
    if a.stratify and labels and a.stratify not in next(iter(labels.values())):
        print(f"FAIL usage: --stratify {a.stratify!r} is not a column of {a.labels}")
        return 2
    ids = [i for i in labels if i and i in inputs]
    missing = sorted(set(labels) - set(inputs))
    if not ids:
        print("UNKNOWN split: no labelled id appears in the input; nothing written")
        return 1
    check, warnings = choose_check(ids, labels, a.stratify, a.check_frac, a.seed)
    tune = sorted(set(ids) - set(check))
    split = {"tune": tune, "check": check, "seed": a.seed, "check_frac": a.check_frac, "stratify": a.stratify,
             "inputs": {"input": a.input, "labels": a.labels}, "hash": inputs_hash(a.input, a.labels),
             "created": dt.datetime.now().isoformat(timespec="seconds")}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(split, indent=1) + "\n", encoding="utf-8")
    for w in warnings:
        print(f"UNKNOWN stratify: {w}")
    if missing:
        print(f"UNKNOWN ids: {len(missing)} labelled ids not in the input, left out: {missing[:5]}")
    print(f"PASS split: {len(tune)} tune / {len(check)} check ids (seed {a.seed}) -> {out}")
    if a.force:
        print("NOTE: split replaced. Re-freeze the baseline and re-measure the noise floor before comparing again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
