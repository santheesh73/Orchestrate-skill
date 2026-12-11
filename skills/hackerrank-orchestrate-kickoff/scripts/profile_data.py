#!/usr/bin/env python3
"""Profile an Orchestrate dataset in the first hour, before any design.

Reports, per CSV: row count, columns, missing values per column, id uniqueness.
With --labels: label distribution per label column, and ids in the labels that
are missing from the sample (or the reverse).
With --eval: sample-vs-eval differences: columns only in one file, categorical
values seen only in eval, and text-length shift per column.
With --allowed COL=a|b|c: allowed values from the contract that never occur in
the sample labels (the hidden set may use them; plan for them anyway).
With --starter DIR: grep problem_statement.md / AGENTS.md / README.md for
contract-looking lines (MUST, columns, allowed values, log.txt, required files)
and print them with file:line as hints for docs/CONTRACT.md. Hints, not truth:
read the files yourself.

Prints PASS/FAIL/UNKNOWN per check. Exit 1 on any FAIL (duplicate or blank ids,
unreadable file, labels/sample id mismatch). Never modifies data.
Standard library only.
"""

# quality: allow-file print_calls — CLI checker: its stdout report is the product, printed by section helpers
from __future__ import annotations

import argparse
import csv
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

CONTRACT_HINT = re.compile(
    r"\b(must|must not|never|exact(ly)?|columns?|allowed values?|one of|in this order|required|"
    r"log\.txt|output\.csv|code\.zip|usage_report|tool=|model=)\b", re.I)
MAX_CATEGORICAL = 20  # a column with at most this many distinct values is treated as categorical

csv.field_size_limit(16 * 1024 * 1024)  # BOUND: allow long free-text cells (16 MB)


def read_csv(path: str) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def profile_one(label: str, path: str, id_col: str | None, out: list[tuple]) -> tuple[list[str], list[dict]]:
    cols, rows = read_csv(path)
    out.append(("PASS", f"{label}.read", f"{path}: {len(rows)} rows, {len(cols)} columns {cols}"))
    missing = {c: sum(1 for r in rows if not (r.get(c) or "").strip()) for c in cols}
    gaps = {c: n for c, n in missing.items() if n}
    out.append(("PASS", f"{label}.missing", f"blank cells per column: {gaps or 'none'}"))
    if id_col:
        if id_col not in cols:
            out.append(("FAIL", f"{label}.ids", f"id column {id_col!r} not in {cols}"))
        else:
            ids = [(r.get(id_col) or "").strip() for r in rows]
            dup = [i for i, n in Counter(ids).items() if n > 1 and i]
            blank = ids.count("")
            ok = not dup and not blank
            out.append(("PASS" if ok else "FAIL", f"{label}.ids",
                        "unique, none blank" if ok else f"duplicates={dup[:5]} blank={blank}"))
    else:
        out.append(("UNKNOWN", f"{label}.ids", "no --id-col given"))
    return cols, rows


def label_report(rows: list[dict], label_cols: list[str], out: list[tuple]) -> None:
    for col in label_cols:
        dist = Counter((r.get(col) or "").strip() for r in rows)
        total = sum(dist.values()) or 1
        shown = ", ".join(f"{k or '<blank>'}={v} ({100 * v / total:.0f}%)" for k, v in dist.most_common(12))
        out.append(("PASS" if col in (rows[0] if rows else {}) else "FAIL", f"labels.{col}", shown or "empty"))


def compare(sample: tuple, evals: tuple, out: list[tuple]) -> None:
    s_cols, s_rows = sample
    e_cols, e_rows = evals
    only = sorted(set(s_cols) ^ set(e_cols))
    out.append(("PASS" if not only else "FAIL", "shift.columns", "same columns" if not only
                else f"columns in only one file: {only}"))
    for col in [c for c in s_cols if c in e_cols]:
        s_vals = {(r.get(col) or "").strip() for r in s_rows}
        e_vals = {(r.get(col) or "").strip() for r in e_rows}
        if len(s_vals | e_vals) <= MAX_CATEGORICAL:
            new = sorted(e_vals - s_vals)
            if new:
                out.append(("PASS", f"shift.{col}", f"values only in eval: {new}"))
            continue
        s_len = [len(r.get(col) or "") for r in s_rows] or [0]
        e_len = [len(r.get(col) or "") for r in e_rows] or [0]
        out.append(("PASS", f"shift.{col}", f"median length sample={statistics.median(s_len):.0f} "
                    f"eval={statistics.median(e_len):.0f}, max eval={max(e_len)}"))


def unseen_allowed(rows: list[dict], allowed: list[str], out: list[tuple]) -> None:
    for item in allowed:
        col, vals = item.split("=", 1)
        seen = {(r.get(col) or "").strip() for r in rows}
        missing = [v for v in vals.split("|") if v not in seen]
        out.append(("PASS", f"labels.unseen.{col}", f"allowed but absent from samples: {missing}" if missing
                    else "every allowed value occurs in the samples"))


def starter_hints(root: str, out: list[tuple], limit: int) -> None:
    names = ["AGENTS.md", "problem_statement.md", "README.md", "CLAUDE.md"]
    found, shown, hidden = False, 0, 0
    for name in names:
        p = Path(root) / name
        if not p.is_file():
            continue
        found = True
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if CONTRACT_HINT.search(line) and len(line.strip()) > 3:
                if shown < limit:
                    print(f"HINT {name}:{n}: {line.strip()[:160]}")
                    shown += 1
                else:
                    hidden += 1
    if hidden:
        print(f"HINT ... {hidden} more lines not shown (raise --max-hints); read the files yourself")
    out.append(("PASS" if found else "FAIL", "starter", f"scanned {root}" if found else f"no starter files in {root}"))


# quality: allow complexity — CLI main, one profile section per branch; pinned by tests
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", help="sample input CSV")
    ap.add_argument("--labels", help="sample labels CSV (e.g. sample_output.csv); may equal --sample")
    ap.add_argument("--eval", help="evaluation input CSV (the rows you will be scored on)")
    ap.add_argument("--id-col", help="id column shared by the files")
    ap.add_argument("--label-col", action="append", default=[], help="label column to profile (repeatable)")
    ap.add_argument("--starter", help="starter repo root: print contract-looking lines as hints")
    ap.add_argument("--max-hints", type=int, default=80, help="hint lines to print (default 80)")
    ap.add_argument("--allowed", action="append", default=[], metavar="COL=a|b|c",
                    help="contract enum: report allowed values never seen in the sample labels")
    a = ap.parse_args(argv)
    if any("=" not in x for x in a.allowed):
        ap.error("--allowed needs COL=a|b|c")
    if not (a.sample or a.eval or a.labels or a.starter):
        ap.error("give at least one of --sample, --eval, --labels, --starter")
    out: list[tuple] = []
    try:
        sample = profile_one("sample", a.sample, a.id_col, out) if a.sample else None
        evals = profile_one("eval", a.eval, a.id_col, out) if a.eval else None
        if a.labels:
            l_cols, l_rows = profile_one("labels", a.labels, a.id_col, out)
            label_report(l_rows, a.label_col or [c for c in l_cols if c != a.id_col], out)
            unseen_allowed(l_rows, a.allowed, out)
            if sample and a.id_col and a.labels != a.sample:
                s_ids = {r.get(a.id_col) for r in sample[1]}
                l_ids = {r.get(a.id_col) for r in l_rows}
                diff = sorted((s_ids ^ l_ids) - {None})
                out.append(("PASS" if not diff else "FAIL", "labels.coverage",
                            "labels cover exactly the sample ids" if not diff else f"id mismatch: {diff[:5]}"))
        if sample and evals:
            compare(sample, evals, out)
            if a.id_col:
                overlap = {r.get(a.id_col) for r in sample[1]} & {r.get(a.id_col) for r in evals[1]}
                out.append(("PASS", "shift.id_overlap", f"{len(overlap)} ids appear in both sample and eval"))
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        out.append(("FAIL", "read", str(exc)))
    if a.starter:
        starter_hints(a.starter, out, a.max_hints)
    for status, name, detail in out:
        print(f"{status} {name}: {detail}")
    fails = sum(r[0] == "FAIL" for r in out)
    print(f"SUMMARY: {fails} FAIL, {sum(r[0] == 'UNKNOWN' for r in out)} UNKNOWN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
