#!/usr/bin/env python3
"""Validate the skills in this repository (run by CI and by tests).

Checks, one PASS/FAIL line per skill and per rule:
  frontmatter   SKILL.md starts with YAML frontmatter holding `name` and `description`
  name          `name` equals the folder name
  description   non-empty, <= 1024 characters
  size          SKILL.md <= 200 lines
  references    every `references/…`, `scripts/…`, `assets/…` path named in SKILL.md exists
                (also `../<other-skill>/…` paths)
  links         every relative Markdown link [text](path) in any .md under the root resolves
  stdlib        every script under skills/*/scripts imports only the standard library

Usage: validate_skills.py [ROOT]   (default: the repo root). Exit 1 on any FAIL.
Standard library only.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

MAX_LINES = 200
MAX_DESCRIPTION = 1024
PATH_RE = re.compile(r"(?:\.\./[a-z0-9-]+/)?(?:references|scripts|assets)/[A-Za-z0-9_.-]+")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def frontmatter(text: str) -> dict[str, str] | None:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def check_skill(skill: Path) -> list[tuple[str, str]]:
    res = []
    md = skill / "SKILL.md"
    if not md.is_file():
        return [("FAIL", f"{skill.name}: no SKILL.md")]
    text = md.read_text(encoding="utf-8")
    fm = frontmatter(text)
    if fm is None:
        return [("FAIL", f"{skill.name}: missing YAML frontmatter")]
    desc = fm.get("description", "")
    res.append(("PASS" if fm.get("name") == skill.name else "FAIL", f"{skill.name}: name={fm.get('name')!r}"))
    res.append(("PASS" if 0 < len(desc) <= MAX_DESCRIPTION else "FAIL", f"{skill.name}: description {len(desc)} chars"))
    n = len(text.splitlines())
    res.append(("PASS" if n <= MAX_LINES else "FAIL", f"{skill.name}: SKILL.md {n} lines"))
    missing = sorted({p for p in PATH_RE.findall(text) if not (skill / p).exists()})
    res.append(("FAIL", f"{skill.name}: missing {missing}") if missing else ("PASS", f"{skill.name}: references exist"))
    return res


def check_links(root: Path) -> list[tuple[str, str]]:
    bad = []
    for md in root.rglob("*.md"):
        if any(part in {".git", "fixtures", "node_modules"} for part in md.parts):
            continue
        for target in LINK_RE.findall(md.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            if path and not (md.parent / path).exists():
                bad.append(f"{md.relative_to(root)} -> {target}")
    return [("FAIL", f"broken links: {bad}")] if bad else [("PASS", "relative Markdown links resolve")]


def check_stdlib(root: Path) -> list[tuple[str, str]]:
    bad = []
    for script in sorted(root.glob("skills/*/scripts/*.py")):
        tree = ast.parse(script.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            bad += [f"{script.relative_to(root)}: {n}" for n in names
                    if n.split(".")[0] not in sys.stdlib_module_names]
    return [("FAIL", f"non-stdlib imports: {bad}")] if bad else [("PASS", "scripts import only the standard library")]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=str(Path(__file__).resolve().parents[1]))
    root = Path(ap.parse_args(argv).root).resolve()
    skills = sorted(p for p in (root / "skills").glob("*") if p.is_dir())
    results = [("PASS" if skills else "FAIL", f"{len(skills)} skills found")]
    for s in skills:
        results += check_skill(s)
    results += check_links(root) + check_stdlib(root)
    for status, msg in results:
        print(f"{status} {msg}")
    fails = sum(r[0] == "FAIL" for r in results)
    print(f"SUMMARY: {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
