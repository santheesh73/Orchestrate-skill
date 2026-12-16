#!/usr/bin/env python3
"""Check evaluation/evaluation.md and evaluation/usage_report.md against the scored requests.

  check_evaluation.py --cases dataset/requests.csv --id-col case_id \
      --evaluation evaluation/evaluation.md --usage evaluation/usage_report.md [--output output.csv]

Editions since September ask for a usage report; December also asks for one evaluator verdict
per scored case. Checks, one PASS/FAIL/UNKNOWN line each:

  verdicts      every scored case id has exactly one verdict entry (a table row, heading or list
                item that starts with the id), each with a reason of a few words
  placeholders  no TODO / TBD / <placeholder> text left in either report
  usage_fields  the usage report names providers/models, model calls, input and output tokens,
                total tokens, tokens per request, estimated total cost and cost per request
  usage_count   a stated request count matches the number of scored cases (UNKNOWN if none stated)
  output_rows   with --output: one output record per scored case id
  secrets       no API keys or credentials in either report

It checks that the reports are complete and consistent, not that the numbers are true: the
usage figures must come from the run that produced the submitted output.csv. Exit 1 on any FAIL.
Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

MIN_REASON_WORDS = 5
USAGE_FIELDS = {
    "providers and models": r"\b(provider|model)s?\b",
    "model calls": r"\b(model )?(calls|requests made|api calls)\b",
    "input tokens": r"\binput\b.{0,25}\btokens?\b|\bprompt tokens\b",
    "output tokens": r"\boutput\b.{0,25}\btokens?\b|\bcompletion tokens\b",
    "total tokens": r"\btotal\b.{0,20}\btokens?\b",
    "tokens per request": r"\b(average|avg|mean|per)\b.{0,30}\btokens?\b|\btokens?\b.{0,30}\bper (request|case)\b",
    "estimated total cost": r"\b(total|estimated)\b.{0,30}\bcost\b",
    "cost per request": r"\bcost\b.{0,30}\bper (request|case)\b|\b(average|avg)\b.{0,20}\bcost\b",
}
PLACEHOLDER = re.compile(r"\bTO" r"DO\b|\bTBD\b|<[a-z_ ]{3,30}>|\bXXX\b|lorem ipsum", re.I)
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_\-]{10,}|\bsk-(?:proj-)?[A-Za-z0-9]{20,}|\bAIza[0-9A-Za-z_\-]{30,}|"
                    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?i:api[_-]?key|secret|token)\s*[=:]\s*['\"]?[A-Za-z0-9_\-.]{20,}")
COUNT = re.compile(r"\b(?:number of |total )?(?:scored )?(?:requests|cases)\b\D{0,25}?(\d[\d,]*)", re.I)


def read_ids(path: str, id_col: str) -> list[str]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or id_col not in reader.fieldnames:
            raise ValueError(f"{path}: no column {id_col!r} (columns: {reader.fieldnames})")
        return [row[id_col].strip() for row in reader if row[id_col].strip()]


def entry_lead(line: str) -> str:
    """The text a verdict entry starts with: first table cell, heading text or list-item text."""
    text = line.strip()
    if text.startswith("|"):
        return text.strip("|").split("|")[0].strip(" `*_")
    match = re.match(r"(?:#{1,6}|[-*+]|\d+[.)])\s+(.*)", text)
    return match.group(1).strip(" `*_") if match else ""


def verdict_entries(text: str, ids: set[str]) -> dict[str, list[str]]:
    """case id -> the full text of each entry that starts with it (plus following indented lines)."""
    found: dict[str, list[str]] = {}
    lines = text.splitlines()
    for number, line in enumerate(lines):
        lead = entry_lead(line)
        token = re.split(r"[\s:,.;)\]—–-]+", lead, maxsplit=1)[0] if lead else ""
        if token in ids:
            body = line
            for follow in lines[number + 1:number + 6]:
                if follow.startswith((" ", "\t")) and follow.strip():
                    body += " " + follow.strip()
                else:
                    break
            found.setdefault(token, []).append(body)
    return found


def check_verdicts(text: str, ids: list[str]) -> tuple[str, str, str]:
    wanted = set(ids)
    found = verdict_entries(text, wanted)
    missing = [i for i in ids if i not in found]
    repeated = [i for i, entries in found.items() if len(entries) > 1]
    thin = [i for i, entries in found.items() if len(entries) == 1
            and len(re.sub(r"[|`*_#-]", " ", entries[0]).replace(i, "").split()) < MIN_REASON_WORDS]
    if missing or repeated or thin:
        return ("FAIL", "verdicts", f"{len(ids)} scored cases; missing {len(missing)} {missing[:5]}, "
                f"more than one entry {len(repeated)} {repeated[:5]}, no reason {len(thin)} {thin[:5]}")
    return ("PASS", "verdicts", f"{len(ids)} scored cases, one entry each with a reason")


def check_usage(text: str, case_count: int) -> list[tuple[str, str, str]]:
    missing = [name for name, pattern in USAGE_FIELDS.items() if not re.search(pattern, text, re.I | re.S)]
    out = [("FAIL", "usage_fields", f"missing {missing}") if missing
           else ("PASS", "usage_fields", "providers/models, calls, input/output/total tokens, per-request and cost named")]
    stated = {int(m.replace(",", "")) for m in COUNT.findall(text)}
    if not stated:
        out.append(("UNKNOWN", "usage_count", "no request count stated; write 'Requests: <n>'"))
    elif case_count in stated:
        out.append(("PASS", "usage_count", f"states {case_count} requests, matching the scored cases"))
    else:
        out.append(("FAIL", "usage_count", f"states {sorted(stated)} but there are {case_count} scored cases"))
    return out


def check_output_rows(output: str, ids: list[str], id_col: str) -> tuple[str, str, str]:
    with open(output, newline="", encoding="utf-8-sig") as fh:
        got = [row.get(id_col, "").strip() for row in csv.DictReader(fh)]
    missing, extra = sorted(set(ids) - set(got)), sorted(set(got) - set(ids))
    if missing or extra or len(got) != len(ids):
        return ("FAIL", "output_rows", f"{len(got)} records for {len(ids)} cases; missing {missing[:5]}, extra {extra[:5]}")
    return ("PASS", "output_rows", f"{len(got)} output records match the scored cases")


def scan_text(texts: dict[str, str]) -> list[tuple[str, str, str]]:
    holders = [f"{name}:{n}" for name, text in texts.items() for n, line in enumerate(text.splitlines(), 1)
               if PLACEHOLDER.search(line)]
    leaks = [f"{name}:{n}" for name, text in texts.items() for n, line in enumerate(text.splitlines(), 1)
             if SECRET.search(line)]
    return [("FAIL", "placeholders", f"{len(holders)} left: {holders[:5]}") if holders
            else ("PASS", "placeholders", "no placeholder text"),
            ("FAIL", "secrets", f"{len(leaks)} possible secrets: {leaks[:5]}") if leaks
            else ("PASS", "secrets", "no likely secrets")]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", required=True, help="scored requests CSV (the one output.csv answers)")
    ap.add_argument("--id-col", default="case_id", help="id column in --cases (default case_id)")
    ap.add_argument("--evaluation", help="evaluation/evaluation.md (one verdict per case)")
    ap.add_argument("--usage", help="evaluation/usage_report.md")
    ap.add_argument("--output", help="output.csv, to confirm one record per scored case")
    a = ap.parse_args(argv)
    if not (a.evaluation or a.usage):
        ap.error("give --evaluation and/or --usage")
    try:
        ids = read_ids(a.cases, a.id_col)
        paths = {name: p for name, p in (("evaluation.md", a.evaluation), ("usage_report.md", a.usage)) if p}
        texts = {name: Path(p).read_text(encoding="utf-8") for name, p in paths.items()}
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        print(f"FAIL input: {exc}")
        return 1
    results = []
    if "evaluation.md" in texts:
        results.append(check_verdicts(texts["evaluation.md"], ids))
    if "usage_report.md" in texts:
        results += check_usage(texts["usage_report.md"], len(ids))
    if a.output:
        results.append(check_output_rows(a.output, ids, a.id_col))
    results += scan_text(texts)
    for status, name, detail in results:
        print(f"{status} {name}: {detail}")
    fails = sum(r[0] == "FAIL" for r in results)
    print(f"SUMMARY: {fails} FAIL, {sum(r[0] == 'UNKNOWN' for r in results)} UNKNOWN (figures are not verified here)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
