#!/usr/bin/env python3
"""Install the enforcement kit (hooks, deny rules, read-only subagents) into a starter repo's .claude/.

Failure it prevents: hard rules that only live in prose (never edit AGENTS.md, keep secrets out,
keep the banked CSV, stop only when the log and output gates pass) being forgotten at hour 20.

What it does, from this skill's assets/claude/ into <starter>/.claude/:
  - hooks/*.py and agents/*.md are copied when absent; an existing file that differs is KEPT and
    reported (UNKNOWN), never overwritten
  - settings.json is written when absent; when present it is MERGED: deny rules are a union in
    order, hook groups are appended only when not already present, every other key is kept.
    The merged diff is printed; the previous file is saved once as settings.json.bak
  - --dry-run prints the same report and diff and writes nothing

Standard-library Python 3.10+. Prints PASS/UNKNOWN per item.
Exit 0 on success, 1 when an existing settings.json is not valid JSON, 2 on usage errors.
"""

from __future__ import annotations

import argparse
import difflib
import json
import shutil
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "claude"


def merge_settings(existing: dict, template: dict) -> dict:
    """Union of permissions.deny and hook groups; everything already in `existing` is kept."""
    merged = json.loads(json.dumps(existing))
    perms = merged.setdefault("permissions", {})
    deny = perms.setdefault("deny", [])
    for rule in template.get("permissions", {}).get("deny", []):
        if rule not in deny:
            deny.append(rule)
    hooks = merged.setdefault("hooks", {})
    for event, groups in template.get("hooks", {}).items():
        current = hooks.setdefault(event, [])
        for group in groups:
            if group not in current:
                current.append(group)
    return merged


def copy_tree(kind: str, target: Path, dry_run: bool) -> list[str]:
    report = []
    for src in sorted(p for p in (ASSETS / kind).glob("*") if p.is_file() and p.suffix in (".py", ".md")):
        dst = target / kind / src.name
        if dst.exists() and dst.read_bytes() != src.read_bytes():
            report.append(f"UNKNOWN {kind}/{src.name}: an existing different file was kept; compare by hand")
            continue
        existed = dst.exists()
        if not existed and not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        verb = "already present" if existed else ("would install" if dry_run else "installed")
        report.append(f"PASS {kind}/{src.name}: {verb}")
    return report


def install_settings(target: Path, dry_run: bool) -> tuple[list[str], int]:
    template = json.loads((ASSETS / "settings.json").read_text(encoding="utf-8"))
    path = target / "settings.json"
    if path.exists():
        before_text = path.read_text(encoding="utf-8")
        try:
            before = json.loads(before_text)
        except ValueError as exc:
            return [f"FAIL settings.json: existing file is not valid JSON ({exc}); nothing changed"], 1
        merged = merge_settings(before, template)
    else:
        before_text, merged = "", template
    after_text = json.dumps(merged, indent=2) + "\n"
    diff = list(difflib.unified_diff(before_text.splitlines(), after_text.splitlines(),
                                     "settings.json (before)", "settings.json (after)", lineterm=""))
    if diff and not dry_run:
        if before_text and not path.with_suffix(".json.bak").exists():
            path.with_suffix(".json.bak").write_text(before_text, encoding="utf-8")
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(after_text, encoding="utf-8")
        tmp.replace(path)
    verb = "merged" if before_text else "created"
    lines = [f"PASS settings.json: {verb if diff else 'already up to date'}"] + diff
    return lines, 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("starter", help="the challenge repo root (where AGENTS.md is)")
    ap.add_argument("--dry-run", action="store_true", help="print the report and diff, write nothing")
    args = ap.parse_args(argv)
    starter = Path(args.starter)
    if not starter.is_dir():
        print(f"FAIL usage: {starter} is not a directory", file=sys.stderr)
        return 2
    target = starter / ".claude"
    if not args.dry_run:
        target.mkdir(exist_ok=True)
    lines, code = install_settings(target, args.dry_run)
    if code == 0:
        lines += copy_tree("hooks", target, args.dry_run) + copy_tree("agents", target, args.dry_run)
    print("\n".join(lines))
    print(("DRY RUN: nothing written" if args.dry_run else "SUMMARY: enforcement kit installed") if code == 0 else
          "SUMMARY: not installed")
    return code


if __name__ == "__main__":
    sys.exit(main())
