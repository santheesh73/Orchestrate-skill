#!/usr/bin/env python3
"""Validate an Orchestrate log.txt against THIS edition's logging rules.

The log path and the required per-entry fields changed between editions
(May/Jun: $HOME/hackerrank_orchestrate/log.txt with tool=; Aug: a per-edition
$HOME folder; Sep/Oct: repo-root log.txt; Oct added model=). Nothing is baked
in: pass the path and fields, or point --contract at docs/CONTRACT.md whose
```json contract``` block holds "log_path", "log_fields" and "log_expect".

Checks (one PASS/FAIL/UNKNOWN line each):
  entries       at least one entry header matched --entry-regex
  session       a SESSION START entry exists
  fields        every entry has exactly one non-empty line per required field
  values        no placeholder / generic / unknown values; tool= is a harness,
                not a model name; model= is a concrete id, not a family name
  expect        field values equal --expect FIELD=VALUE (case-insensitive)
  prompts       every non-session entry has a non-empty prompt block
  order         timestamps never go backwards (append-only)
  secrets       no API keys, tokens or private keys

Exit 0 when every check passes, 1 on any FAIL, 2 on usage error.
UNKNOWN (e.g. unparseable timestamps) never counts as a pass in the summary.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime

DEFAULT_ENTRY_REGEX = r"^##\s*\[(?P<ts>[^\]]+)\]\s*(?P<title>.*)$"
DEFAULT_PROMPT_HEADER = "User Prompt"
SECTION_HEADERS = ("Agent Response Summary", "Actions:", "Context:")

GENERIC = {
    "ai", "llm", "assistant", "agent", "bot", "chatbot", "model", "unknown", "none",
    "n/a", "na", "tbd", "todo", "ide", "ai assistant", "coding agent", "ai agent",
    "harness", "default", "latest",
}
MODEL_TOKENS = {
    "claude", "opus", "sonnet", "haiku", "fable", "gpt", "chatgpt", "o1", "o3", "o4",
    "gemini", "flash", "pro", "llama", "mistral", "mixtral", "deepseek", "qwen", "grok",
    "mini", "turbo", "instant", "preview", "latest", "1m",
}
SECRET_PATTERNS = [
    ("Anthropic key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{10,}")),
    ("OpenAI-style key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{20,}")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}\b")),
    ("Private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9_\-.=]{20,}")),
]


def load_contract(path: str) -> dict:
    """Return the JSON object inside the first ```json contract``` fence of CONTRACT.md."""
    text = open(path, encoding="utf-8").read()
    m = re.search(r"```json contract\s*\n(.*?)\n```", text, re.S)
    if not m:
        raise ValueError(f"{path}: no ```json contract``` block found")
    return json.loads(m.group(1))


def split_entries(lines: list[str], entry_re: re.Pattern) -> list[dict]:
    entries: list[dict] = []
    for n, line in enumerate(lines, 1):
        m = entry_re.match(line)
        if m:
            entries.append({"line": n, "ts": m.groupdict().get("ts", ""),
                            "title": m.groupdict().get("title", "").strip(), "body": []})
        elif entries:
            entries[-1]["body"].append(line)
    return entries


def field_values(body: list[str], field: str) -> list[str]:
    pat = re.compile(rf"^\s*[*-]?\s*{re.escape(field)}\s*[=:]\s*(.*)$", re.I)
    return [m.group(1).strip() for line in body if (m := pat.match(line))]


def bad_value(field: str, value: str) -> str | None:
    v = value.strip().strip("`'\"").lower()
    if not v:
        return "blank"
    if v in GENERIC or "<" in v or "{" in v or "placeholder" in v or "exact_" in v:
        return f"placeholder/generic value {value!r}"
    words = re.split(r"[\s\-_./]+", v)
    if field == "tool" and all(w in MODEL_TOKENS or re.fullmatch(r"[\d.]+", w) for w in words if w):
        return f"tool={value!r} is a model name, not the harness"
    if field == "model" and not re.search(r"\d", v):
        return f"model={value!r} is a family/label, not an exact model id"
    return None


def prompt_text(body: list[str], header: str) -> str:
    out, inside = [], False
    for line in body:
        if line.strip().lower().startswith(header.lower()):
            inside = True
            rest = line.split(":", 1)[1] if ":" in line else ""
            out.append(rest)
            continue
        if inside and any(line.strip().startswith(h) for h in SECTION_HEADERS):
            break
        if inside:
            out.append(line)
    return "\n".join(out).strip()


def parse_ts(raw: str) -> datetime | None:
    raw = raw.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


# quality: allow complexity — one branch per AGENTS.md log rule, each with a negative control
def check(text: str, fields: list[str], expect: dict, entry_regex: str, prompt_header: str) -> list[tuple]:
    """Return a list of (status, check, detail) tuples."""
    results: list[tuple] = []
    entries = split_entries(text.splitlines(), re.compile(entry_regex))
    if not entries:
        return [("FAIL", "entries", f"no line matched entry regex {entry_regex!r}")]
    results.append(("PASS", "entries", f"{len(entries)} entries"))
    has_start = any("session start" in e["title"].lower() for e in entries)
    results.append(("PASS" if has_start else "FAIL", "session", "SESSION START present" if has_start
                    else "no SESSION START entry"))
    field_errs, value_errs, expect_errs, prompt_errs = [], [], [], []
    for e in entries:
        where = f"line {e['line']} ({e['title'][:40]!r})"
        for f in fields:
            vals = field_values(e["body"], f)
            if len(vals) != 1:
                field_errs.append(f"{where}: {len(vals)} {f}= lines (need exactly 1)")
                continue
            why = bad_value(f, vals[0])
            if why:
                value_errs.append(f"{where}: {why}")
            if f in expect and vals[0].strip().lower() != expect[f].strip().lower():
                expect_errs.append(f"{where}: {f}={vals[0]!r} != expected {expect[f]!r}")
        if "session start" not in e["title"].lower() and not prompt_text(e["body"], prompt_header):
            prompt_errs.append(f"{where}: empty or missing {prompt_header!r} block")
    for name, errs, ok in (("fields", field_errs, f"each entry has exactly one of {fields}"),
                           ("values", value_errs, "no placeholder/generic/model-as-tool values"),
                           ("prompts", prompt_errs, "every turn entry has a prompt block")):
        results.append(("FAIL", name, "; ".join(errs[:5]) + (" ..." if len(errs) > 5 else "")) if errs
                       else ("PASS", name, ok))
    if expect:
        results.append(("FAIL", "expect", "; ".join(expect_errs[:5])) if expect_errs
                       else ("PASS", "expect", f"values match {expect}"))
    stamps = [parse_ts(e["ts"]) for e in entries]
    if any(s is None for s in stamps):
        results.append(("UNKNOWN", "order", "some timestamps are not ISO-8601; order not checked"))
    else:
        try:
            back = [entries[i]["line"] for i in range(1, len(stamps)) if stamps[i] < stamps[i - 1]]
        except TypeError:
            back = []
            results.append(("UNKNOWN", "order", "mixed naive/aware timestamps"))
        if not any(r[1] == "order" for r in results):
            results.append(("FAIL", "order", f"timestamp goes backwards at lines {back}") if back
                           else ("PASS", "order", "timestamps non-decreasing"))
    hits = [name for name, pat in SECRET_PATTERNS if pat.search(text)]
    results.append(("FAIL", "secrets", "possible " + ", ".join(hits)) if hits else ("PASS", "secrets", "none found"))
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", nargs="?", help="path to log.txt (or take log_path from --contract)")
    ap.add_argument("--contract", help="docs/CONTRACT.md with a ```json contract``` block")
    ap.add_argument("--fields", help="comma-separated required fields, e.g. tool,model (default: tool)")
    ap.add_argument("--expect", action="append", default=[], metavar="FIELD=VALUE",
                    help='required exact value, e.g. --expect "tool=Claude Code" (repeatable)')
    ap.add_argument("--entry-regex", default=DEFAULT_ENTRY_REGEX, help="regex for an entry header line")
    ap.add_argument("--prompt-header", default=DEFAULT_PROMPT_HEADER, help="label that starts the prompt block")
    a = ap.parse_args(argv)
    contract: dict = {}
    if a.contract:
        try:
            contract = load_contract(a.contract)
        except (OSError, ValueError) as exc:
            print(f"FAIL contract: {exc}")
            return 2
    path = a.log or contract.get("log_path")
    if not path:
        ap.error("give a log path or a --contract with log_path")
    path = os.path.expandvars(os.path.expanduser(path))
    fields = [f.strip() for f in (a.fields or ",".join(contract.get("log_fields", ["tool"]))).split(",") if f.strip()]
    expect = dict(contract.get("log_expect", {}))
    for item in a.expect:
        if "=" not in item:
            ap.error(f"--expect needs FIELD=VALUE, got {item!r}")
        k, v = item.split("=", 1)
        expect[k.strip()] = v.strip()
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError as exc:
        print(f"FAIL read: {exc}")
        return 1
    results = check(text, fields, expect, a.entry_regex, a.prompt_header)
    for status, name, detail in results:
        print(f"{status} {name}: {detail}")
    fails = sum(r[0] == "FAIL" for r in results)
    unknown = sum(r[0] == "UNKNOWN" for r in results)
    print(f"SUMMARY {path}: {fails} FAIL, {unknown} UNKNOWN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
