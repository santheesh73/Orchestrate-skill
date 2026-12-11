#!/usr/bin/env python3
"""PostToolUse hook: after an Edit/Write to a shipped source file, report shape and quality problems.

Runs two test-fix scripts on the one edited file and passes their problems back to Claude as
additionalContext:
  code_shape.py    FAIL lines (long functions, to-do markers, absolute paths, secrets)
  code_quality.py  FAIL/WARN lines of the cheap per-file checks only: bare_except, print_calls,
                   unused_imports, public_type_hints (rules: build skill references/code-quality.md)
Shipped source means .py/.ts/.tsx/.js/.jsx outside tests/, analysis/, scratch/ and .claude/.
Each script is capped at 4 s. It never blocks: it always exits 0. Standard library only.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # never leave __pycache__ in the participant repo
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_gate import find_script, read_event  # noqa: E402

SOURCE = {".py", ".ts", ".tsx", ".js", ".jsx"}
TIMEOUT_SECONDS = 4
QUALITY_CHECKS = "bare_except,print_calls,unused_imports,public_type_hints"
SKIP_DIRS = {"tests", "test", "analysis", "scratch", ".claude", "node_modules", ".venv", "venv"}


def is_shipped(path: Path, root: Path) -> bool:
    if path.suffix not in SOURCE or not path.is_file():
        return False
    try:
        parts = path.resolve().relative_to(root.resolve()).parts
    except ValueError:
        return False
    return not SKIP_DIRS.intersection(parts[:-1])


def run_script(script: Path, args: list[str]) -> list[str]:
    """stdout lines of one checker, or [] if it times out."""
    try:
        proc = subprocess.run([sys.executable, "-I", str(script), *args], capture_output=True, text=True,
                              timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return []
    return proc.stdout.splitlines()


def shape_fails(script: Path, path: Path) -> list[str]:
    lines = run_script(script, [str(path), "--max-lines", "1000000"])
    return [ln for ln in lines if ln.startswith("FAIL") and not ln.startswith("FAIL size")]


def quality_problems(script: Path, path: Path) -> list[str]:
    """FAIL/WARN header lines of the cheap checks, each followed by its indented findings."""
    problems, keep = [], False
    for line in run_script(script, [str(path), "--only", QUALITY_CHECKS]):
        if not line.startswith("  "):
            keep = line.startswith(("FAIL", "WARN")) and not line.startswith(("FAIL allows", "WARN allows"))
        if keep:
            problems.append(line)
    return problems


def main() -> int:
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(__doc__)
        return 0
    event = read_event()
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd())
    raw = (event.get("tool_input") or {}).get("file_path")
    if not raw:
        return 0
    path = Path(raw) if Path(raw).is_absolute() else root / raw
    if not is_shipped(path, root):
        return 0
    shape, quality = find_script("code_shape.py"), find_script("code_quality.py")
    problems = (shape_fails(shape, path) if shape else []) + (quality_problems(quality, path) if quality else [])
    if problems:
        note = (f"code_shape/code_quality warnings for {path} (fix before freeze; rules in the build skill's "
                "references/code-quality.md):\n" + "\n".join(problems))
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
