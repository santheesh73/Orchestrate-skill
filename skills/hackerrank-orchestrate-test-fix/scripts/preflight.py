#!/usr/bin/env python3
"""Check an output CSV against the contract before every bank and every submit.

Reads the expected shape from docs/CONTRACT.md (```json contract``` block with
"columns", "id_column", "inputs", "enums", "nonempty", "justification_column")
or from flags. Checks, one PASS/FAIL/UNKNOWN line each:

  encoding       UTF-8 (BOM noted), parseable CSV, no ragged rows
  header         exact columns in exact order
  ids            one row per input id: none missing, none extra, none duplicated
  enums          every enum column holds only allowed values
  nonempty       required columns never blank
  justification  not blank, not generic boilerplate, not duplicated across most rows
  order          rows sorted by id, when the contract says so: "sorted_by_id": "natural"
                 (case_9 < case_10, the usual meaning when ids have mixed widths) or
                 "lexical" (plain string order); true means natural
  json           cells of "json_columns" parse as JSON of the stated kind (array/object);
  wire_format    with "json_compact": true, each JSON cell is single-line compact JSON (no spaces
                 after , or :); with "line_endings": "LF", the file has no CR bytes (December);
                 domain rules inside the JSON belong in your own writer's validator

Exit 0 when nothing FAILs, 1 on FAIL, 2 on usage error. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter

GENERIC = re.compile(
    r"^(n/?a|none|null|tbd|todo|see above|based on (the )?(analysis|evidence|data)|"
    r"(this|the) (request|row|case|item) (is|was) (processed|handled|analy[sz]ed)\.?|ok|done)$", re.I)
MIN_JUSTIFICATION_CHARS = 25  # BOUND: shorter than a clause cannot cite evidence
DUPLICATE_SHARE = 0.5  # JUDGEMENT: one sentence reused on >50% of rows is a template, not a justification

csv.field_size_limit(16 * 1024 * 1024)  # BOUND: allow long free-text cells (16 MB)


def load_contract(path: str) -> dict:
    text = open(path, encoding="utf-8").read()
    m = re.search(r"```json contract\s*\n(.*?)\n```", text, re.S)
    if not m:
        raise ValueError(f"{path}: no ```json contract``` block found")
    return json.loads(m.group(1))


def read_rows(path: str) -> tuple[list[str], list[list[str]], bool]:
    raw = open(path, "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    return (rows[0] if rows else []), rows[1:], bom


def check_justification(spec: dict, header: list[str], recs: list[dict], id_col: str | None) -> tuple:
    jcol = spec.get("justification_column")
    if not jcol or jcol not in header:
        return ("UNKNOWN", "justification", "no justification column given")
    texts = [(r.get(jcol) or "").strip() for r in recs]
    weak = [r.get(id_col, i) for i, (r, t) in enumerate(zip(recs, texts, strict=True))
            if len(t) < MIN_JUSTIFICATION_CHARS or GENERIC.match(t)]
    top, n = Counter(texts).most_common(1)[0] if texts else ("", 0)
    msgs = []
    if weak:
        msgs.append(f"{len(weak)} blank/short/generic, e.g. ids {weak[:5]}")
    if texts and n / len(texts) > DUPLICATE_SHARE and len(texts) > 3:
        msgs.append(f"{n}/{len(texts)} rows share one text: {top[:60]!r}")
    return ("FAIL", "justification", "; ".join(msgs)) if msgs else ("PASS", "justification", "specific and varied")


def natural_key(value: str) -> list:
    """case_9 < case_10: digit runs compare as numbers."""
    return [(0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.split(r"(\d+)", value) if t]


def check_wire_format(spec: dict, output: str, recs: list[dict], id_col: str | None) -> list[tuple]:
    """Serialization rules some editions state: LF line endings and compact single-line JSON cells."""
    out = []
    if spec.get("line_endings") == "LF":
        crlf = open(output, "rb").read().count(b"\r")
        out.append(("FAIL", "line_endings", f"{crlf} carriage returns; write the file with newline='\\n' (LF only)") if crlf
                   else ("PASS", "line_endings", "LF only"))
    if spec.get("json_compact"):
        for col in spec.get("json_columns") or {}:
            loose = []
            for r in recs:
                cell = r.get(col) or ""
                try:
                    value = json.loads(cell)
                except json.JSONDecodeError:
                    continue  # json.<col> already reports unparseable cells
                forms = {json.dumps(value, separators=(",", ":"), ensure_ascii=a) for a in (False, True)}
                if cell not in forms:
                    loose.append(r.get(id_col, "?"))
            out.append(("FAIL", f"compact.{col}", f"{len(loose)} cells not compact single-line JSON, e.g. {loose[:5]}") if loose
                       else ("PASS", f"compact.{col}", "compact single-line JSON"))
    return out


def check_order_and_json(spec: dict, recs: list[dict], id_col: str | None) -> list[tuple]:
    out = []
    mode = spec.get("sorted_by_id")
    if mode and id_col:
        mode = "lexical" if mode == "lexical" else "natural"
        keys = [natural_key(r.get(id_col, "")) if mode == "natural" else r.get(id_col, "") for r in recs]
        bad = next((i for i in range(1, len(keys)) if keys[i] < keys[i - 1]), None)
        out.append(("FAIL", "order", f"not in {mode} {id_col} order at row {bad + 2} ({recs[bad].get(id_col)!r})")
                   if bad is not None else ("PASS", "order", f"sorted by {id_col} ({mode})"))
    kinds = {"array": list, "object": dict}
    for col, kind in (spec.get("json_columns") or {}).items():
        bad = []
        for r in recs:
            try:
                ok = isinstance(json.loads(r.get(col) or ""), kinds.get(kind, object))
            except json.JSONDecodeError:
                ok = False
            if not ok:
                bad.append(r.get(id_col, "?"))
        out.append(("FAIL", f"json.{col}", f"{len(bad)} cells not a JSON {kind}, e.g. {bad[:5]}") if bad
                   else ("PASS", f"json.{col}", f"every cell is a JSON {kind}"))
    return out


# quality: allow complexity — one branch per contract check, printed in a fixed order
def run(spec: dict, output: str) -> list[tuple]:
    out: list[tuple] = []
    try:
        header, rows, bom = read_rows(output)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return [("FAIL", "encoding", str(exc))]
    ragged = [i + 2 for i, r in enumerate(rows) if len(r) != len(header)]
    out.append(("FAIL", "encoding", f"ragged rows at lines {ragged[:5]}") if ragged
               else ("PASS", "encoding", f"UTF-8{' with BOM' if bom else ''}, {len(rows)} rows"))
    cols = spec.get("columns")
    if cols:
        out.append(("PASS", "header", "exact columns and order") if header == cols
                   else ("FAIL", "header", f"got {header}, expected {cols}"))
    else:
        out.append(("UNKNOWN", "header", "no expected columns given"))
    recs = [dict(zip(header, r, strict=False)) for r in rows]
    id_col = spec.get("id_column")
    if id_col and id_col in header:
        ids = [r[id_col].strip() for r in recs]
        dup = [i for i, n in Counter(ids).items() if n > 1]
        problems = []
        if dup:
            problems.append(f"duplicated {dup[:5]}")
        if spec.get("inputs"):
            with open(spec["inputs"], newline="", encoding="utf-8-sig") as fh:
                want = {(r.get(id_col) or "").strip() for r in csv.DictReader(fh)}
            missing, extra = sorted(want - set(ids)), sorted(set(ids) - want)
            if missing:
                problems.append(f"missing {len(missing)}: {missing[:5]}")
            if extra:
                problems.append(f"extra {len(extra)}: {extra[:5]}")
            detail = f"{len(want)} input ids covered once each"
        else:
            detail = "unique (no --inputs, coverage UNKNOWN)"
        out.append(("FAIL", "ids", "; ".join(problems)) if problems else ("PASS", "ids", detail))
    else:
        out.append(("UNKNOWN" if not id_col else "FAIL", "ids", f"id column {id_col!r} not available"))
    bad = []
    for col, allowed in (spec.get("enums") or {}).items():
        allowed_set = set(allowed)
        bad += [f"{col}={r.get(col)!r}" for r in recs if r.get(col) not in allowed_set]
    out.append(("FAIL", "enums", f"{len(bad)} bad values, e.g. {bad[:5]}") if bad
               else ("PASS" if spec.get("enums") else "UNKNOWN", "enums", "all allowed" if spec.get("enums")
                     else "no enums given"))
    blanks = [f"{c}@{r.get(id_col, i)}" for c in spec.get("nonempty", []) for i, r in enumerate(recs)
              if not (r.get(c) or "").strip()]
    out.append(("FAIL", "nonempty", f"{len(blanks)} blanks, e.g. {blanks[:5]}") if blanks
               else ("PASS", "nonempty", f"no blanks in {spec.get('nonempty', [])}"))
    out.append(check_justification(spec, header, recs, id_col))
    out += check_order_and_json(spec, recs, id_col)
    out += check_wire_format(spec, output, recs, id_col)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("output", help="output CSV to check")
    ap.add_argument("--contract", help="docs/CONTRACT.md with a ```json contract``` block")
    ap.add_argument("--columns", help="expected columns, comma-separated, in order")
    ap.add_argument("--id-col", help="id column")
    ap.add_argument("--inputs", help="input CSV that needs exactly one output row per id")
    ap.add_argument("--enum", action="append", default=[], metavar="COL=a|b|c", help="allowed values (repeatable)")
    ap.add_argument("--nonempty", action="append", default=[], help="column that must never be blank")
    ap.add_argument("--justification-col", help="free-text justification column")
    a = ap.parse_args(argv)
    spec: dict = {}
    if a.contract:
        try:
            spec = load_contract(a.contract)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"FAIL contract: {exc}")
            return 2
    if a.columns:
        spec["columns"] = [c.strip() for c in a.columns.split(",")]
    spec["id_column"] = a.id_col or spec.get("id_column")
    spec["inputs"] = a.inputs or spec.get("inputs")
    spec["justification_column"] = a.justification_col or spec.get("justification_column")
    spec["nonempty"] = a.nonempty or spec.get("nonempty", [])
    enums = dict(spec.get("enums") or {})
    for item in a.enum:
        if "=" not in item:
            ap.error(f"--enum needs COL=a|b, got {item!r}")
        col, vals = item.split("=", 1)
        enums[col] = vals.split("|")
    spec["enums"] = enums
    try:
        results = run(spec, a.output)
    except OSError as exc:
        results = [("FAIL", "inputs", str(exc))]
    for status, name, detail in results:
        print(f"{status} {name}: {detail}")
    fails = sum(r[0] == "FAIL" for r in results)
    print(f"SUMMARY {a.output}: {fails} FAIL, {sum(r[0] == 'UNKNOWN' for r in results)} UNKNOWN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
