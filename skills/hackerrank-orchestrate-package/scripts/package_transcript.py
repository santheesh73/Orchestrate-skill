#!/usr/bin/env python3
"""Build and check the December transcript upload: agent-trace.zip and chat_transcript.zip.

  package_transcript.py --repo . [--check-only] [--force]

From the repository root it reads `log.txt` and the staged `agent-trace/<tool>/...` folder (see the
starter's agent_trace_instructions.md), then writes:

  agent-trace.zip        agent-trace/<tool>/... exactly as staged
  chat_transcript.zip    log.txt and agent-trace.zip at the archive root, no enclosing folder

Checks before writing: log.txt present and non-empty; at least one trace file in a tool folder;
no auth, config or .env files staged; no likely secrets in any text file; no nested archive inside
the staged traces. After writing it lists both archives, runs the zip integrity test and confirms
the two root entries. It never overwrites an existing archive unless you pass --force, and it
prints TRANSCRIPT BUILT, never a promise about the score. Uploading stays your action.
Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

TRACE_DIR, LOG_NAME = "agent-trace", "log.txt"
TRACE_ZIP, OUTER_ZIP = "agent-trace.zip", "chat_transcript.zip"
FORBIDDEN_NAMES = {"auth.json", "config.toml", ".env", "credentials.json", "id_rsa", "id_ed25519", "cookies.sqlite"}
TEXT_SUFFIXES = {".jsonl", ".json", ".md", ".txt", ".log", ".yaml", ".yml", ".toml"}
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_\-]{10,}|\bsk-(?:proj-)?[A-Za-z0-9]{20,}|\bghp_[A-Za-z0-9]{30,}|"
                    r"\bAIza[0-9A-Za-z_\-]{30,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----")


def staged_files(repo: Path) -> list[Path]:
    root = repo / TRACE_DIR
    return sorted(p for p in root.rglob("*") if p.is_file()) if root.is_dir() else []


def check_log(repo: Path) -> tuple[str, str, str]:
    log = repo / LOG_NAME
    if not log.is_file():
        return ("FAIL", "log", f"{LOG_NAME} not found in {repo}")
    if not log.read_text(encoding="utf-8", errors="replace").strip():
        return ("FAIL", "log", f"{LOG_NAME} is empty")
    return ("PASS", "log", f"{LOG_NAME} present ({log.stat().st_size} bytes); validate it with check_log.py")


def check_traces(repo: Path, files: list[Path]) -> list[tuple[str, str, str]]:
    root = repo / TRACE_DIR
    if not files:
        return [("FAIL", "traces", f"{TRACE_DIR}/ is missing or empty; stage sessions as {TRACE_DIR}/<tool>/...")]
    loose = [p.name for p in files if len(p.relative_to(root).parts) < 2]
    forbidden = [p.relative_to(repo).as_posix() for p in files if p.name.lower() in FORBIDDEN_NAMES]
    nested = [p.relative_to(repo).as_posix() for p in files if p.suffix.lower() in {".zip", ".tar", ".gz", ".7z"}]
    tools = sorted({p.relative_to(root).parts[0] for p in files if len(p.relative_to(root).parts) > 1})
    return [
        ("FAIL", "traces", f"files outside a tool folder: {loose[:5]}") if loose
        else ("PASS", "traces", f"{len(files)} trace files for tools {tools}"),
        ("FAIL", "no_auth_files", f"auth or config files staged: {forbidden[:5]}") if forbidden
        else ("PASS", "no_auth_files", "no auth, config or .env files staged"),
        ("FAIL", "no_nested_archive", f"archives inside the traces: {nested[:5]}") if nested
        else ("PASS", "no_nested_archive", "no archive inside the staged traces"),
    ]


def check_secrets(repo: Path, files: list[Path]) -> tuple[str, str, str]:
    hits = []
    for path in [repo / LOG_NAME, *files]:
        if path.suffix.lower() not in TEXT_SUFFIXES or not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if SECRET.search(line):
                hits.append(f"{path.relative_to(repo).as_posix()}:{number}")
    return ("FAIL", "secrets", f"{len(hits)} likely secrets: {hits[:5]}; redact the staged copy and note it in log.txt") \
        if hits else ("PASS", "secrets", "no likely secrets in log.txt or staged traces")


def write_archives(repo: Path, files: list[Path]) -> None:
    with zipfile.ZipFile(repo / TRACE_ZIP, "w", zipfile.ZIP_DEFLATED) as inner:
        for path in files:
            inner.write(path, path.relative_to(repo).as_posix())
    with zipfile.ZipFile(repo / OUTER_ZIP, "w", zipfile.ZIP_DEFLATED) as outer:
        outer.write(repo / LOG_NAME, LOG_NAME)
        outer.write(repo / TRACE_ZIP, TRACE_ZIP)


def verify_archives(repo: Path) -> list[tuple[str, str, str]]:
    results = []
    for name in (TRACE_ZIP, OUTER_ZIP):
        with zipfile.ZipFile(repo / name) as archive:
            bad = archive.testzip()
            results.append(("FAIL", "zip_test", f"{name}: first bad member {bad}") if bad
                           else ("PASS", "zip_test", f"{name}: {len(archive.namelist())} members pass the integrity test"))
    with zipfile.ZipFile(repo / OUTER_ZIP) as outer:
        names = sorted(outer.namelist())
    results.append(("PASS", "outer_root", f"{OUTER_ZIP} root entries: {names}") if names == sorted([LOG_NAME, TRACE_ZIP])
                   else ("FAIL", "outer_root", f"{OUTER_ZIP} must hold only {LOG_NAME} and {TRACE_ZIP}, found {names}"))
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, type=Path, help="repository root holding log.txt and agent-trace/")
    ap.add_argument("--check-only", action="store_true", help="run the checks and write nothing")
    ap.add_argument("--force", action="store_true", help="replace existing archives (otherwise move them aside)")
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    files = staged_files(repo)
    results = [check_log(repo), *check_traces(repo, files), check_secrets(repo, files)]
    clash = [n for n in (TRACE_ZIP, OUTER_ZIP) if (repo / n).exists()]
    if clash and not a.check_only and not a.force:
        results.append(("FAIL", "no_overwrite", f"{clash} already exist; move them aside or pass --force"))
    if not any(r[0] == "FAIL" for r in results) and not a.check_only:
        write_archives(repo, files)
        results += verify_archives(repo)
    for status, name, detail in results:
        print(f"{status} {name}: {detail}")
    fails = sum(r[0] == "FAIL" for r in results)
    built = not fails and not a.check_only
    print(f"SUMMARY: {fails} FAIL" + ("; TRANSCRIPT BUILT (inspect it, then upload it yourself)" if built else ""))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
