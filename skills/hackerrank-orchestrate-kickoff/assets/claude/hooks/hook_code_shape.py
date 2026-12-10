#!/usr/bin/env python3
"""PostToolUse hook: after an Edit/Write to a shipped source file, report code-shape FAILs to Claude.

Runs code_shape.py (from the test-fix skill) on the one edited file and passes only its FAIL lines
back as additionalContext. Shipped source means .py/.ts/.tsx/.js/.jsx outside tests/, analysis/,
scratch/ and .claude/. It never blocks: it always exits 0. Standard library only.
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
SKIP_DIRS = {"tests", "test", "analysis", "scratch", ".claude", "node_modules", ".venv", "venv"}


def is_shipped(path: Path, root: Path) -> bool:
    if path.suffix not in SOURCE or not path.is_file():
        return False
    try:
        parts = path.resolve().relative_to(root.resolve()).parts
    except ValueError:
        return False
    return not SKIP_DIRS.intersection(parts[:-1])


def shape_fails(script: Path, path: Path) -> list[str]:
    try:
        proc = subprocess.run([sys.executable, "-I", str(script), str(path), "--max-lines", "1000000"],
                              capture_output=True, text=True, timeout=5)
    except subprocess.TimeoutExpired:
        return []
    return [ln for ln in proc.stdout.splitlines() if ln.startswith("FAIL") and not ln.startswith("FAIL size")]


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
    script = find_script("code_shape.py")
    if script is None:
        return 0
    fails = shape_fails(script, path)
    if fails:
        note = "code_shape warnings for " + str(path) + " (fix before freeze, see test-fix skill):\n" + "\n".join(fails)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
