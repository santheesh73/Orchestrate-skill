#!/usr/bin/env python3
"""Shared helpers for the optimization loop (split_samples, experiment, prompt_ab, history).

Not a command: run it only for --help. It holds the pieces every loop script must agree on:
  - the tune/check split file (runs/split.json) and its input hash
  - the noise file (runs/noise.json) and the per-part noise floor (flipping ids inside a part)
  - per-part accuracy and the upgraded keep rule
  - COST: lines printed by the participant's run command
  - the runs/history.csv row format

Keep rule (change-record.md): KEEP only if the primary field's gain on TUNE beats the tune noise
floor, no field drops on CHECK by more than the check noise floor, and BROKE is 0 or every broken
row is explained. A tune gain with a check drop is REVERT (overfitting). Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

csv.field_size_limit(16 * 1024 * 1024)  # BOUND: allow long free-text cells (16 MB)

HISTORY_COLUMNS = ["id", "time", "kind", "class", "hypothesis", "field", "tune_right", "tune_n", "check_right",
                   "check_n", "all_right", "all_n", "tune_gain", "check_delta", "fixed", "broke", "churn",
                   "blast_sample", "blast_eval", "cost_usd", "tokens", "verdict", "reason", "other_fields"]
COST_RE = re.compile(r"^COST:\s*\$?([0-9]*\.?[0-9]+)(?:.*?tokens=(\d+))?", re.M)


def load_csv(path: str | Path, id_col: str) -> dict[str, dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return {(r.get(id_col) or "").strip(): r for r in csv.DictReader(fh)}


def inputs_hash(*paths: str | Path) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def load_split(path: str | Path) -> tuple[dict, str]:
    """Return (split, problem). problem is "" when the stored hash still matches the stored input files."""
    split = json.loads(Path(path).read_text(encoding="utf-8"))
    files = [split["inputs"]["input"], split["inputs"]["labels"]]
    base = Path(path).resolve().parent.parent  # runs/split.json -> repo root
    resolved = [p if Path(p).is_absolute() or Path(p).exists() else base / p for p in files]
    try:
        current = inputs_hash(*resolved)
    except OSError as exc:
        return split, f"cannot re-hash split inputs: {exc}"
    if current != split["hash"]:
        return split, "split inputs changed since the split was made (hash mismatch): comparisons are invalid"
    return split, ""


def part_ids(split: dict | None, part: str, ids) -> set[str]:
    ids = set(ids)
    if split is None or part == "all":
        return ids
    return ids & set(split[part])


def load_noise(path: str | Path | None) -> dict | None:
    return json.loads(Path(path).read_text(encoding="utf-8")) if path else None


def floor_for(noise: dict | None, field: str, ids) -> int:
    """Noise floor inside a set of ids: how many of them flipped between cold runs."""
    if not noise:
        return 0
    flipping = set(noise.get("fields", {}).get(field, {}).get("flipping_ids", []))
    return len(flipping & set(ids))


def canonical(value: str | None, as_json: bool) -> str:
    text = (value or "").strip()
    if not as_json:
        return text
    try:
        return json.dumps(json.loads(text), sort_keys=True, separators=(",", ":"))
    except ValueError:
        return text


def accuracy(pred: dict, gold: dict, field: str, ids, as_json: bool = False) -> tuple[int, int]:
    ids = [i for i in ids if i in gold]
    right = sum(1 for i in ids if i in pred and canonical(pred[i].get(field), as_json) == canonical(gold[i].get(field), as_json))
    return right, len(ids)


def keep_rule(primary: dict, fields: list[dict], unexplained_broke: list[str], fixes_defect: bool) -> tuple[str, str]:
    """primary/fields hold tune_gain, tune_floor, check_delta, check_floor, field. Returns (verdict, reason)."""
    for f in fields:
        if f["check_delta"] < -f["check_floor"]:
            why = "overfitting: tune gain but check dropped" if primary["tune_gain"] > 0 else "check dropped"
            return "REVERT", f"{why} ({f['field']} check {f['check_delta']:+d} beyond floor {f['check_floor']})"
    if unexplained_broke:
        return "REVERT", f"BROKE {len(unexplained_broke)} unexplained: {unexplained_broke[:8]}"
    need = 0 if fixes_defect else primary["tune_floor"]
    if primary["tune_gain"] <= need:
        label = "defect fix needs a gain of at least 1 row" if fixes_defect else "gain not above the noise floor"
        return "REVERT", f"{label} ({primary['field']} tune {primary['tune_gain']:+d}, floor {primary['tune_floor']})"
    why = "contract/safety defect fix" if fixes_defect else f"tune gain {primary['tune_gain']:+d} > floor {primary['tune_floor']}"
    return "KEEP", f"{why}; check held; no unexplained BROKE"


def parse_cost(text: str) -> tuple[float | None, int | None]:
    """Sum every `COST: <usd> [tokens=<n>]` line the run command printed."""
    hits = COST_RE.findall(text or "")
    if not hits:
        return None, None
    tokens = [int(t) for _, t in hits if t]
    return round(sum(float(c) for c, _ in hits), 6), (sum(tokens) if tokens else None)


def append_history(path: str | Path, row: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=HISTORY_COLUMNS, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in HISTORY_COLUMNS})


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
