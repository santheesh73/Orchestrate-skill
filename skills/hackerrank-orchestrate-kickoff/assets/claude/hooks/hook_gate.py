#!/usr/bin/env python3
"""Stop hook for a HackerRank Orchestrate challenge repo: block stopping while a gate FAILs.

Installed by the kickoff skill into <starter>/.claude/hooks/ and wired in .claude/settings.json.
Claude Code passes the hook JSON on stdin. Behaviour:
  - stop_hook_active is true          -> exit 0 at once (never loops)
  - docs/.gate-off exists             -> skip every check, say so, exit 0 (emergencies only)
  - no docs/CONTRACT.md contract block -> exit 0 (early kickoff is never blocked)
  - contract present                  -> check_log.py --contract docs/CONTRACT.md
  - contract + output CSV present     -> also preflight.py --contract docs/CONTRACT.md <output>
  - any FAIL line                     -> exit 2; stderr names the check, the first 3 FAIL lines and the
                                         command that reproduces it (Claude reads it and fixes the cause)
  - skill scripts not found           -> one warning, exit 0 (a missing install never blocks)
Scripts are found via $ORCHESTRATE_SKILL_DIR, then ~/.claude/skills and ~/.agents/skills, then a
"skill_dir" key in the contract block. Standard library only; each check is capped at 1.4 s.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

BLOCK = 2
TIMEOUT = 1.4
CONTRACT = Path("docs/CONTRACT.md")
GATE_OFF = Path("docs/.gate-off")


def read_event() -> dict:
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def load_contract(root: Path) -> dict | None:
    path = root / CONTRACT
    if not path.is_file():
        return None
    match = re.search(r"```json contract\s*\n(.*?)\n```", path.read_text(encoding="utf-8", errors="replace"), re.S)
    if not match:
        return None
    try:
        data = json.loads(match.group(1))
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def search_roots(contract: dict | None) -> list[Path]:
    roots = []
    if os.environ.get("ORCHESTRATE_SKILL_DIR"):
        roots.append(Path(os.environ["ORCHESTRATE_SKILL_DIR"]).expanduser())
    home = Path.home()
    roots += [home / ".claude" / "skills", home / ".agents" / "skills"]
    if contract and isinstance(contract.get("skill_dir"), str):
        roots.append(Path(contract["skill_dir"]).expanduser())
    return roots


def find_script(name: str, contract: dict | None = None) -> Path | None:
    """Return the first <root>/hackerrank-orchestrate-*/scripts/<name> (or <root>/[scripts/]<name>)."""
    for root in search_roots(contract):
        for pattern in (f"hackerrank-orchestrate-*/scripts/{name}", f"scripts/{name}", name):
            hits = sorted(root.glob(pattern)) if root.is_dir() else []
            if hits:
                return hits[0]
    return None


def run_check(script: Path, args: list[str], root: Path) -> tuple[str, list[str]]:
    """Run one checker; return (status, FAIL lines). status is ok, fail or timeout."""
    try:
        proc = subprocess.run([sys.executable, "-I", str(script), *args], cwd=root, capture_output=True,
                              text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return "timeout", []
    fails = [ln for ln in proc.stdout.splitlines() + proc.stderr.splitlines() if ln.startswith("FAIL")]
    return ("fail" if fails else "ok"), fails


def block_message(check: str, fails: list[str], command: str) -> str:
    lines = [f"Orchestrate gate: {check} FAILED, so this turn cannot end yet."]
    lines += ["  " + ln[:300] for ln in fails[:3]]
    if len(fails) > 3:
        lines.append(f"  ... and {len(fails) - 3} more FAIL lines")
    lines.append(f"Reproduce: {command}")
    lines.append("Fix the cause. Do not disable the hook; docs/.gate-off is for emergencies and goes in docs/DECISIONS.md.")
    return "\n".join(lines)


def plan_checks(root: Path, contract: dict) -> list[tuple[str, str, list[str]]]:
    checks = [("log check", "check_log.py", ["--contract", CONTRACT.as_posix()])]
    output = contract.get("output", "output.csv") if isinstance(contract.get("output"), str) else "output.csv"
    if (root / output).is_file():
        checks.append(("output preflight", "preflight.py", ["--contract", CONTRACT.as_posix(), output]))
    return checks


def main() -> int:
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(__doc__)
        return 0
    event = read_event()
    if event.get("stop_hook_active"):
        return 0
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd())
    if (root / GATE_OFF).exists():
        print("Orchestrate gate is OFF (docs/.gate-off exists): no checks ran.", file=sys.stderr)
        return 0
    contract = load_contract(root)
    if contract is None:
        return 0
    for check, name, args in plan_checks(root, contract):
        script = find_script(name, contract)
        if script is None:
            print(f"Orchestrate gate: {name} not found (set ORCHESTRATE_SKILL_DIR); not blocking.", file=sys.stderr)
            return 0
        status, fails = run_check(script, args, root)
        if status == "timeout":
            print(f"Orchestrate gate: {check} timed out; not blocking.", file=sys.stderr)
        elif status == "fail":
            print(block_message(check, fails, f"python3 {script} {' '.join(args)}"), file=sys.stderr)
            return BLOCK
    return 0


if __name__ == "__main__":
    sys.exit(main())
