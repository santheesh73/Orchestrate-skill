#!/usr/bin/env python3
"""Check the shape of the code you will ship against winner-sized targets.

  code_shape.py code/ main.py --exclude "analysis/*" --exclude "tests/*"

Winners shipped ~2.5-4.5k lines; the Oct #50 audit lost code points on an
11.5k-line zip with 120-368-line functions. Checks, one PASS/FAIL line each:

  size          non-blank shipped lines <= --max-lines (default 4500)
  functions     no function longer than --max-func lines (default 60).
                Python via ast (exact). JS/TS via brace matching (approximate,
                labelled as such; braces inside strings can confuse it).
  todos         no to-do / fix-me markers left in comments
  commented     no block of >= 3 consecutive commented-out code lines
  abs_paths     no hardcoded absolute paths (/home/, /Users/, C:\\...)
  secrets       no likely API keys or assigned secrets

Tests are counted only if you pass them; keep analysis/profiling code out of the
paths you pass (it should not ship). Exit 1 on any FAIL. Standard library only.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import os
import re
import sys

PY = {".py"}
BRACE = {".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".cache", "cache"}
TODO = re.compile(r"(#|//|/\*)\s*(TO" r"DO|FIX" r"ME|X" r"XX|HA" r"CK)\b")  # split so this file passes itself
ABS_PATH = re.compile(r"""['"](/home/|/Users/|/root/|[A-Za-z]:\\\\)[^'"]*['"]""")
SECRET = re.compile(r"(sk-ant-[A-Za-z0-9_\-]{10,}|\bsk-(?:proj-)?[A-Za-z0-9]{20,}|\bAKIA[0-9A-Z]{16}\b|"
                    r"\bgh[pousr]_[A-Za-z0-9]{30,}|\bAIza[0-9A-Za-z_\-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
                    r"""\b(?i:api[_-]?key|secret|password|token)\s*[=:]\s*['"][A-Za-z0-9_\-.]{16,}['"])""")
CODE_COMMENT = re.compile(r"^\s*(#|//)\s*(def |class |import |from |return\b|if .*:|for .*:|while .*|"
                          r"[A-Za-z_][\w.]*\s*=\s*\S|[A-Za-z_][\w.]*\(.*\)\s*;?$|const |let |function )")


def portable_relpath(path: str) -> str:
    """Path relative to the working directory with / separators, or as given across Windows drives."""
    try:
        return os.path.relpath(path).replace(os.sep, "/")
    except ValueError:  # Windows: path and working directory are on different drives
        return path.replace(os.sep, "/")


def files(paths: list[str], exclude: list[str]) -> list[str]:
    out = []
    for root in paths:
        if os.path.isfile(root):
            out.append(root)
            continue
        for d, dirs, names in os.walk(root):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            out += [os.path.join(d, n) for n in names if os.path.splitext(n)[1] in PY | BRACE]
    return sorted(p for p in out if not any(fnmatch.fnmatch(p.replace(os.sep, "/"), e) or
                                            fnmatch.fnmatch(portable_relpath(p), e)
                                            for e in exclude))


def py_functions(src: str) -> list[tuple[str, int, int]]:
    tree = ast.parse(src)
    return [(n.name, n.lineno, n.end_lineno - n.lineno + 1) for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def brace_functions(src: str) -> list[tuple[str, int, int]]:
    """Approximate: a function starts at a `function x(` / `x = (...) =>` / method line ending in `{`."""
    head = re.compile(r"(function\s+(\w+)|(\w+)\s*=\s*(async\s*)?\([^)]*\)\s*=>|^\s*(async\s+)?(\w+)\s*\([^)]*\)\s*{)")
    lines, out, i = src.splitlines(), [], 0
    while i < len(lines):
        m = head.search(lines[i])
        if m and "{" in lines[i] and not lines[i].lstrip().startswith(("if", "for", "while", "switch", "catch")):
            name = next(g for g in (m.group(2), m.group(3), m.group(6), "anonymous") if g)
            depth, j = 0, i
            while j < len(lines):
                depth += lines[j].count("{") - lines[j].count("}")
                if depth <= 0 and j > i or (depth == 0 and j == i and "}" in lines[j]):
                    break
                j += 1
            out.append((name, i + 1, j - i + 1))
        i += 1
    return out


def commented_blocks(lines: list[str]) -> list[int]:
    hits, run, start = [], 0, 0
    for n, line in enumerate(lines + [""], 1):
        if CODE_COMMENT.match(line):
            run, start = run + 1, start or n
        else:
            if run >= 3:
                hits.append(start)
            run, start = 0, 0
    return hits


def scan(paths: list[str], exclude: list[str], max_lines: int, max_func: int) -> list[tuple]:
    found = files(paths, exclude)
    if not found:
        return [("UNKNOWN", "size", "no .py/.js/.ts files found under the given paths")]
    total, long_f, todos, comments, abs_p, secrets, approx = 0, [], [], [], [], [], False
    for p in found:
        src = open(p, encoding="utf-8", errors="replace").read()
        lines = src.splitlines()
        total += sum(1 for line in lines if line.strip())
        ext = os.path.splitext(p)[1]
        try:
            funcs = py_functions(src) if ext in PY else brace_functions(src)
        except SyntaxError as exc:
            long_f.append(f"{p}: unparseable ({exc.msg})")
            funcs = []
        approx |= ext in BRACE
        long_f += [f"{p}:{ln} {name}() {size} lines" for name, ln, size in funcs if size > max_func]
        for n, line in enumerate(lines, 1):
            if TODO.search(line):
                todos.append(f"{p}:{n}")
            if ABS_PATH.search(line):
                abs_p.append(f"{p}:{n}")
            if SECRET.search(line):
                secrets.append(f"{p}:{n}")
        comments += [f"{p}:{n}" for n in commented_blocks(lines)]

    def line(name: str, hits: list[str], ok: str) -> tuple:
        return ("FAIL", name, f"{len(hits)}: {hits[:6]}") if hits else ("PASS", name, ok)

    note = " (JS/TS sizes approximate)" if approx else ""
    return [
        ("PASS" if total <= max_lines else "FAIL", "size",
         f"{total} non-blank lines in {len(found)} files (target <= {max_lines})"),
        line("functions", long_f, f"no function over {max_func} lines{note}"),
        line("todos", todos, "no to-do markers in comments"),
        line("commented", comments, "no commented-out code blocks"),
        line("abs_paths", abs_p, "no hardcoded absolute paths"),
        line("secrets", secrets, "no likely secrets"),
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="shipped source files or folders")
    ap.add_argument("--exclude", action="append", default=[], help="glob to skip, e.g. 'analysis/*' (repeatable)")
    ap.add_argument("--max-lines", type=int, default=4500, help="shipped non-blank line budget (default 4500)")
    ap.add_argument("--max-func", type=int, default=60, help="longest allowed function (default 60)")
    a = ap.parse_args(argv)
    for p in a.paths:
        if not os.path.exists(p):
            ap.error(f"{p} does not exist")
    results = scan(a.paths, a.exclude, a.max_lines, a.max_func)
    for status, name, detail in results:
        print(f"{status} {name}: {detail}")
    fails = sum(r[0] == "FAIL" for r in results)
    unknown = sum(r[0] == "UNKNOWN" for r in results)
    print(f"SUMMARY: {fails} FAIL, {unknown} UNKNOWN")
    return 1 if fails or unknown else 0


if __name__ == "__main__":
    sys.exit(main())
