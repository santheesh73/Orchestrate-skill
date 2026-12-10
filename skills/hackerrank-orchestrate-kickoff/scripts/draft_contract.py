#!/usr/bin/env python3
"""Draft docs/CONTRACT.draft.md from the starter's sample output CSV (kickoff, hour 0-1).

Failure it prevents: a hand-typed contract with a column in the wrong order, a missed allowed
value or a JSON block the checkers cannot read, found only when preflight fails at hour 20.

What it writes (every inferred field is labelled INFERRED; you confirm each against
problem_statement.md, then rename the file to docs/CONTRACT.md yourself):
  - output columns in order, and the id column (first column unless --id-col)
  - whether the id column is unique in the sample output
  - the row count relationship between the input CSV (--input) and the sample output
  - allowed values seen per low-cardinality column ("observed in sample, confirm against the
    statement"), plus values the statement lists in backticks on a line naming that column
  - a ```json contract``` block in the format check_log.py and preflight.py read, with the log
    fields left as TODO for you to fill from AGENTS.md

Safety: it never writes docs/CONTRACT.md, and it refuses to replace an existing draft unless
--force is given. Reads only; runs no participant code. Standard-library Python 3.10+.
Exit 0 on success, 1 when the sample has no data rows (UNKNOWN), 2 on usage errors.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

MAX_ENUM = 12
JUSTIFY_HINTS = ("justification", "reason", "explanation", "rationale")


def read_csv(path: Path) -> tuple[list[str], list[dict]]:
    csv.field_size_limit(16 * 1024 * 1024)
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def statement_values(statement: str, column: str, columns: list[str]) -> list[str]:
    """Backticked values on statement lines that name the column (e.g. "`decision` must be one of: `a`, `b`").

    Other column names are skipped, so a line that lists the header is not read as allowed values."""
    found = []
    for line in statement.splitlines():
        if re.search(rf"\b{re.escape(column)}\b", line):
            found += [v for v in re.findall(r"`([^`\s]+)`", line) if v not in columns and v not in found]
    return found


def is_json_cell(value: str) -> bool:
    if not value.strip().startswith(("[", "{")):
        return False
    try:
        json.loads(value)
    except ValueError:
        return False
    return True


def infer_columns(cols: list[str], rows: list[dict], statement: str) -> dict:
    enums, notes, nonempty, json_cols = {}, {}, [], {}
    for col in cols:
        values = [r.get(col) or "" for r in rows]
        distinct = sorted({v for v in values if v})
        if all(values):
            nonempty.append(col)
        if values and all(is_json_cell(v) for v in values if v) and any(values):
            json_cols[col] = "array" if values[0].lstrip().startswith("[") else "object"
            continue
        if 0 < len(distinct) <= min(MAX_ENUM, max(2, len(rows) // 2)):
            listed = statement_values(statement, col, cols) if statement else []
            enums[col] = distinct + [v for v in listed if v not in distinct]
            notes[col] = (distinct, [v for v in listed if v not in distinct])
    justification = next((c for c in cols if any(h in c.lower() for h in JUSTIFY_HINTS)), None)
    return {"enums": enums, "enum_notes": notes, "nonempty": nonempty, "json_columns": json_cols,
            "justification": justification}


def row_relation(ids: list[str], input_path: Path | None, id_col: str) -> str:
    if input_path is None:
        return f"UNKNOWN: no --input given; the sample output has {len(ids)} rows."
    in_cols, in_rows = read_csv(input_path)
    if id_col not in in_cols:
        return f"UNKNOWN: input {input_path} has no column {id_col!r}; {len(in_rows)} input rows vs {len(ids)} output rows."
    in_ids = {r[id_col] for r in in_rows}
    out_ids = set(ids)
    if in_ids == out_ids and len(ids) == len(in_rows):
        return f"INFERRED: one output row per input row ({len(in_rows)} input rows, {len(ids)} output rows, same ids)."
    return (f"INFERRED: {len(in_rows)} input rows vs {len(ids)} output rows; {len(in_ids - out_ids)} input ids have no "
            f"output row and {len(out_ids - in_ids)} output ids are not in the input. Confirm the rule in the statement.")


def build_block(args, cols: list[str], id_col: str, info: dict) -> dict:
    block = {"output": "output.csv", "id_column": id_col, "columns": cols, "enums": info["enums"],
             "nonempty": info["nonempty"]}
    if args.input:
        block["inputs"] = args.input
    if info["justification"]:
        block["justification_column"] = info["justification"]
    if info["json_columns"]:
        block["json_columns"] = info["json_columns"]
    block.update({"log_path": "TODO", "log_fields": ["TODO"], "log_expect": {"tool": "TODO"}})
    return block


def render(args, cols: list[str], rows: list[dict], id_col: str, info: dict) -> str:
    ids = [r.get(id_col, "") for r in rows]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    lines = ["# CONTRACT (DRAFT): confirm every field, then rename to docs/CONTRACT.md", "",
             f"Drafted by draft_contract.py from `{args.labels}`. Every field below is INFERRED from the sample.",
             "Confirm each one against `problem_statement.md` and `AGENTS.md`, fix what differs, fill the TODO log",
             "fields, then rename this file to `docs/CONTRACT.md` and say in the log that you checked it.", "",
             "## Output columns (INFERRED, in order)", ""]
    lines += [f"{n}. `{c}`" for n, c in enumerate(cols, 1)]
    lines += ["", f"- Id column: `{id_col}` (INFERRED: first column unless --id-col)",
              f"- Id unique in sample output: {'yes' if not dupes else 'NO, duplicates ' + str(dupes[:5])} (INFERRED)",
              f"- Rows: {row_relation(ids, Path(args.input) if args.input else None, id_col)}", "",
              "## Allowed values (observed in sample, confirm against the statement)", ""]
    for col, (seen, listed) in info["enum_notes"].items():
        extra = f"; statement also lists {listed} (not seen in sample)" if listed else ""
        lines.append(f"- `{col}`: {seen}{extra}. INFERRED")
    if info["json_columns"]:
        lines += ["", f"- JSON-in-cell columns: {info['json_columns']} (INFERRED)"]
    lines += ["", "## Log contract", "", "TODO from AGENTS.md: log path, required fields, expected values.", "",
              "```json contract", json.dumps(build_block(args, cols, id_col, info), indent=1), "```", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", required=True, help="the starter's sample output CSV (with labels)")
    ap.add_argument("--input", help="the input CSV the output rows correspond to (for the row-count relation)")
    ap.add_argument("--statement", help="problem_statement.md (optional: adds allowed values it lists)")
    ap.add_argument("--id-col", help="id column (default: the first column)")
    ap.add_argument("--out", default="docs/CONTRACT.draft.md", help="draft path (default docs/CONTRACT.draft.md)")
    ap.add_argument("--force", action="store_true", help="replace an existing draft (never CONTRACT.md)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    if out.name == "CONTRACT.md":
        print("FAIL usage: refusing to write CONTRACT.md; write the draft and rename it yourself", file=sys.stderr)
        return 2
    if out.exists() and not args.force:
        print(f"FAIL usage: {out} exists; pass --force to replace the draft", file=sys.stderr)
        return 2
    try:
        cols, rows = read_csv(Path(args.labels))
        statement = Path(args.statement).read_text(encoding="utf-8") if args.statement else ""
    except OSError as exc:
        print(f"FAIL usage: {exc}", file=sys.stderr)
        return 2
    if not rows:
        print(f"UNKNOWN rows: {args.labels} has no data rows; nothing drafted")
        return 1
    id_col = args.id_col or cols[0]
    if id_col not in cols:
        print(f"FAIL usage: id column {id_col!r} not in {cols}", file=sys.stderr)
        return 2
    info = infer_columns(cols, rows, statement)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(args, cols, rows, id_col, info), encoding="utf-8")
    print(f"PASS draft: wrote {out} ({len(cols)} columns, {len(info['enums'])} enum columns, all INFERRED)")
    print("NEXT: confirm each field against problem_statement.md, fill the TODO log fields, rename to docs/CONTRACT.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
