#!/usr/bin/env python3
"""Check how each shipped file is written: errors, logging, names, types, size of decisions, hygiene.

  code_quality.py code/ main.py --exclude "tests/*" --exclude "analysis/*" [--strict] [--json]

The rules, the rubric line each serves and BAD -> GOOD examples are in the build skill's
references/code-quality.md (§ numbers below). Python is checked exactly via ast; JS/TS by regex,
and those findings are labelled APPROX.

  check                level                           rule
  bare_except          FAIL                            no `except:`/BaseException/silent Exception (§4)
  broad_except         WARN (FAIL --strict)            `except Exception` only in --boundary (§4)
  print_calls          FAIL                            print only inside main()/__main__ (§5)
  unused_imports       FAIL                            every import used (§10)
  public_type_hints    WARN (FAIL --strict)            public functions fully annotated (§2)
  banned_names         WARN                            no data/tmp/res/helper/utils.py/single letters (§1)
  too_many_params      WARN                            <= 5 parameters (§7)
  nesting_depth        WARN                            control flow nested <= 4 (§7)
  complexity           WARN > 10, FAIL > 15            cyclomatic complexity per function (§7)
  magic_numbers        WARN                            only 0, 1, -1, 2 in decide/ and agent/ logic (§6)
  duplicate_blocks     WARN                            no 6+ identical lines in two places (§7)
  over_abstraction     WARN                            no one-method classes, one-impl ABC/Protocol,
                                                       pass-through wrappers (§3)
  generated_in_source  FAIL                            no csv/jsonl/log/pkl/sqlite/cache/__pycache__ in
                                                       the source paths unless git-ignored (§11)
  prompt_literals      WARN                            no string over 400 chars in agent/ (§3)
  docstrings           WARN                            modules and public functions in decide/, agent/ (§7)
  syntax               FAIL                            every Python file parses (§8)
  ruff                 FAIL on errors, UNKNOWN if absent  `ruff check` with the solution config (§8)
  allows               WARN                            every allow has a reason and suppresses something

Allow a deliberate finding on its line, on the comment line above it, or on the `def` line:
  # quality: allow <check> — <reason>          (whole file, in the module header:)
  # quality: allow-file <check> — <reason>
An allow with no reason, an unknown check, or allow-file below the first def/class is rejected.
Every allow is listed in the summary. Findings are capped at 10 per check ("+N more").
Exit 1 only on FAIL; UNKNOWN and WARN exit 0; 2 on a usage error (including no source files found).
Standard library only.
"""

from __future__ import annotations

import argparse
import fnmatch
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tokenize
from dataclasses import asdict, dataclass, replace
from pathlib import Path

sys.dont_write_bytecode = True  # never leave __pycache__ beside the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))
from quality_checks import (  # noqa: E402
    CHECKS,
    CROSS_FILE_CHECKS,
    FAIL,
    WARN,
    Finding,
    Options,
    SourceFile,
    parse_python,
    run_file_checks,
)

PY_EXT = {".py"}
JS_EXT = {".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs"}
GENERATED_DIRS = {"__pycache__", "cache", ".cache", "runs", "logs", "banked", ".pytest_cache", ".ruff_cache",
                  ".mypy_cache", ".ipynb_checkpoints", ".venv", "venv", "node_modules"}
GENERATED_EXT = {".csv", ".jsonl", ".log", ".pkl", ".pickle", ".sqlite", ".sqlite3", ".db", ".ipynb", ".pyc"}
WALK_SKIP = GENERATED_DIRS | {".git", "dist", "build"}
STRICT_CHECKS = {"broad_except", "public_type_hints"}
NOT_ALLOWABLE = {"ruff", "allows", "syntax"}
MAX_SHOWN = 10
RUFF_TIMEOUT_SECONDS = 30
ALLOW_RE = re.compile(r"(?:#|//)\s*quality:\s*allow(?P<scope>-file)?\s+(?P<check>[\w-]+)(?P<rest>.*)$")
RUFF_LINE = re.compile(r"^(?P<path>.+?):(?P<line>\d+):\d+: (?P<message>.+)$")


class NoSourcesError(ValueError):
    """No .py/.js/.ts file under the given paths: a usage error, never a silent pass."""


@dataclass(frozen=True)
class Allow:
    path: str
    line: int
    check: str
    reason: str
    whole_file: bool
    problem: str = ""  # non-empty: rejected, with why


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str
    detail: str
    findings: tuple[Finding, ...] = ()


# --- collecting files ------------------------------------------------------------------------------

def display_path(path: Path) -> str:
    """The path relative to the working directory, or as given when that is impossible."""
    try:
        relative = os.path.relpath(path)
    except ValueError:  # Windows: path and working directory are on different drives
        return Path(path).as_posix()
    return Path(path if relative.startswith("..") else relative).as_posix()


def is_excluded(path: Path, root: Path, patterns: list[str]) -> bool:
    candidates = {display_path(path), path.as_posix()}
    if root.is_dir():
        candidates.add(path.relative_to(root).as_posix())
    return any(fnmatch.fnmatch(candidate, pattern) for candidate in candidates for pattern in patterns)


def walk(roots: list[Path], skip_dirs: set[str]) -> list[tuple[Path, Path]]:
    """(root, file) for every file under the roots, not entering skip_dirs."""
    found = []
    for root in roots:
        if root.is_file():
            found.append((root, root))
            continue
        for folder, dirs, names in os.walk(root):
            dirs[:] = sorted(name for name in dirs if name not in skip_dirs)
            found += [(root, Path(folder) / name) for name in sorted(names)]
    return found


def load_sources(roots: list[Path], exclude: list[str]) -> list[SourceFile]:
    sources = []
    for root, path in walk(roots, WALK_SKIP):
        if path.suffix not in PY_EXT | JS_EXT or is_excluded(path, root, exclude):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        sources.append(SourceFile(display_path(path), text, "py" if path.suffix in PY_EXT else "js"))
    return sources


# --- checks that need the filesystem or another program ------------------------------------------

def git_ignored(paths: list[Path]) -> set[Path]:
    """Paths git would ignore; empty when git or a repository is missing (so presence alone FAILs)."""
    if not paths or shutil.which("git") is None:
        return set()
    cwd = paths[0].resolve().parent
    # Ask about every path in order and read the answers in the same order: comparing git's echoed
    # path text with ours breaks on Windows (8.3 short names, slash direction, drive case).
    listing = "".join(git_path(path, cwd) + "\0" for path in paths)
    try:
        proc = subprocess.run(["git", "check-ignore", "--stdin", "-z", "-v", "-n"], input=listing,
                              capture_output=True, text=True, cwd=cwd, timeout=RUFF_TIMEOUT_SECONDS)
    except (OSError, subprocess.TimeoutExpired):
        return set()
    fields = proc.stdout.split("\0")
    sources = fields[0:len(fields) - 1:4]  # -z -v: source, line, pattern, path per input path
    return {path.resolve() for path, source in zip(paths, sources, strict=False) if source}


def git_path(path: Path, cwd: Path) -> str:
    """The path as git should read it: relative to cwd with / separators where possible."""
    try:
        return Path(os.path.relpath(path.resolve(), cwd)).as_posix()
    except ValueError:  # Windows: a different drive from cwd
        return path.resolve().as_posix()


def generated_candidates(roots: list[Path], exclude: list[str]) -> list[Path]:
    """Generated dirs (reported once, not entered) and generated files inside the source roots."""
    found = []
    for root in (root for root in roots if root.is_dir()):
        for folder, dirs, names in os.walk(root):
            found += [Path(folder) / name for name in dirs if name in GENERATED_DIRS]
            dirs[:] = [name for name in dirs if name not in GENERATED_DIRS and name != ".git"]
            found += [Path(folder) / name for name in names if Path(name).suffix in GENERATED_EXT]
    return [path for path in found if not any(fnmatch.fnmatch(display_path(path), pattern) or
                                              fnmatch.fnmatch(path.name, pattern) for pattern in exclude)]


def check_generated(roots: list[Path], exclude: list[str]) -> tuple[list[Finding], str]:
    candidates = generated_candidates(roots, exclude)
    ignored = git_ignored(candidates)
    findings = [Finding("generated_in_source", display_path(path), 0,
                        "generated artifact inside the source paths and not git-ignored", FAIL)
                for path in candidates if path.resolve() not in ignored]
    note = f"; {len(candidates) - len(findings)} git-ignored generated path(s) present, never shipped" \
        if len(candidates) > len(findings) else ""
    return findings, note


def check_ruff(sources: list[SourceFile], ruff_bin: str | None) -> CheckResult:
    files = [src.path for src in sources if src.lang == "py"]
    if not files:
        return CheckResult("ruff", "PASS", "no Python files")
    if ruff_bin is None:
        return CheckResult("ruff", "UNKNOWN", "ruff is not on PATH; stdlib checks still ran (say so at the gate)")
    try:
        proc = subprocess.run([ruff_bin, "check", "--no-cache", "--quiet", "--output-format", "concise", *files],
                              capture_output=True, text=True, timeout=RUFF_TIMEOUT_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CheckResult("ruff", "UNKNOWN", f"ruff did not run ({type(exc).__name__})")
    findings = ruff_findings(proc.stdout)
    if proc.returncode not in (0, 1) or (proc.returncode == 1 and not findings):
        return CheckResult("ruff", "UNKNOWN", f"ruff exited {proc.returncode}: {proc.stderr.strip()[:200]}")
    return CheckResult("ruff", "FAIL" if findings else "PASS",
                       f"{len(findings)} ruff errors" if findings else "ruff check clean", findings)


def ruff_findings(stdout: str) -> tuple[Finding, ...]:
    matches = [RUFF_LINE.match(line) for line in stdout.splitlines()]
    return tuple(Finding("ruff", display_path(Path(match["path"])), int(match["line"]), match["message"], FAIL)
                 for match in matches if match)


# --- allows ------------------------------------------------------------------------------------------

def comment_lines(src: SourceFile) -> list[tuple[int, str]]:
    """(line, comment text): real comment tokens for Python, // comments for JS/TS (approx)."""
    if src.lang != "py":
        return [(number, line[line.index("//"):]) for number, line in enumerate(src.lines, 1) if "//" in line]
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(src.text).readline))
    except (tokenize.TokenError, SyntaxError):
        return []
    return [(token.start[0], token.string) for token in tokens if token.type == tokenize.COMMENT]


def header_end(src: SourceFile) -> int:
    """First line of a def or class: allow-file must sit above it."""
    if src.tree is None:
        return len(src.lines) + 1
    starts = [node.lineno for node in src.tree.body if hasattr(node, "decorator_list")]
    return min(starts, default=len(src.lines) + 1)


def parse_allows(src: SourceFile) -> list[Allow]:
    allows = []
    for line, comment in comment_lines(src):
        match = ALLOW_RE.search(comment)
        if not match:
            continue
        check, whole_file = match["check"], bool(match["scope"])
        reason = match["rest"].strip().lstrip("—–-:").strip()
        problem = ("no reason given" if len(reason) < 3 else
                   f"unknown check `{check}`" if check not in CHECKS else
                   f"`{check}` cannot be allowed here" if check in NOT_ALLOWABLE else
                   "allow-file must be in the module header" if whole_file and line >= header_end(src) else "")
        allows.append(Allow(src.path, line, check, reason, whole_file, problem))
    return allows


def matching_allow(item: Finding, allows: list[Allow], comment_only: set[tuple[str, int]]) -> Allow | None:
    for allow in allows:
        if allow.problem or allow.check != item.check or allow.path != item.path:
            continue
        above = allow.line == item.line - 1 and (allow.path, allow.line) in comment_only
        if allow.whole_file or allow.line == item.line or above:
            return allow
    return None


def apply_allows(findings: list[Finding], allows: list[Allow], sources: list[SourceFile]
                 ) -> tuple[list[Finding], set[Allow]]:
    comment_only = {(src.path, number) for src in sources for number, line in enumerate(src.lines, 1)
                    if line.strip().startswith(("#", "//"))}
    kept, used = [], set()
    for item in findings:
        allow = matching_allow(item, allows, comment_only)
        if allow is None:
            kept.append(item)
        else:
            used.add(allow)
    return kept, used


def allow_findings(allows: list[Allow], used: set[Allow], ran: set[str]) -> list[Finding]:
    out = [Finding("allows", allow.path, allow.line, f"rejected allow for `{allow.check}`: {allow.problem}", WARN)
           for allow in allows if allow.problem]
    out += [Finding("allows", allow.path, allow.line, f"allow for `{allow.check}` suppresses nothing; delete it", WARN)
            for allow in allows if not allow.problem and allow.check in ran and allow not in used]
    return out


# --- running and reporting -------------------------------------------------------------------------

def collect_findings(sources: list[SourceFile], opts: Options, selected: set[str]) -> list[Finding]:
    findings = []
    for src in sources:
        if src.lang == "py":
            try:
                parse_python(src)
            except SyntaxError as exc:
                findings.append(Finding("syntax", src.path, exc.lineno or 0, f"does not parse: {exc.msg}", FAIL))
                continue
        findings += run_file_checks(src, opts, selected)
    parsed = [src for src in sources if src.lang != "py" or src.tree is not None]
    for name, check in CROSS_FILE_CHECKS.items():
        findings += check(parsed) if name in selected else []
    return findings


def summarize(name: str, findings: list[Finding], note: str = "") -> CheckResult:
    levels = {item.level for item in findings}
    status = FAIL if FAIL in levels else WARN if WARN in levels else "PASS"
    approx = " (APPROX for JS/TS)" if any(item.approx for item in findings) else ""
    detail = f"{len(findings)} finding(s){approx}{note}" if findings else f"clean{note}"
    return CheckResult(name, status, detail, tuple(sorted(findings, key=lambda item: (item.path, item.line))))


def gather(args: argparse.Namespace, sources: list[SourceFile]) -> tuple[list[Finding], str]:
    """Every finding before allows, with --strict applied, plus the generated_in_source note."""
    selected = set(args.only)
    findings = collect_findings(sources, Options(boundaries=tuple(args.boundary)), selected)
    note = ""
    if "generated_in_source" in selected:
        generated, note = check_generated([Path(path) for path in args.paths], args.exclude)
        findings += generated
    if args.strict:
        findings = [replace(item, level=FAIL) if item.check in STRICT_CHECKS else item for item in findings]
    return findings, note


def run_checks(args: argparse.Namespace) -> tuple[list[CheckResult], list[Allow]]:
    sources = load_sources([Path(path) for path in args.paths], args.exclude)
    if not sources:
        raise NoSourcesError(f"code_quality.py: no .py/.js/.ts files under {', '.join(args.paths)}")
    findings, note = gather(args, sources)
    allows = [allow for src in sources for allow in parse_allows(src)]
    findings, used = apply_allows(findings, allows, sources)
    findings += allow_findings(allows, used, set(args.only))
    shown = [name for name in CHECKS if name in {*args.only, "allows", "syntax"} and name != "ruff"]
    results = [summarize(name, [item for item in findings if item.check == name],
                         note if name == "generated_in_source" else "") for name in shown]
    if "ruff" in args.only:
        results.insert(len(results) - 1, check_ruff(sources, args.ruff_bin))
    return results, [allow for allow in allows if allow in used]


def text_report(results: list[CheckResult], allows: list[Allow]) -> list[str]:
    lines = []
    for result in results:
        lines.append(f"{result.status} {result.name}: {result.detail}")
        info = CHECKS[result.name]
        for item in result.findings[:MAX_SHOWN]:
            tag = "[APPROX] " if item.approx else ""
            where = f"{item.path}:{item.line}" if item.line else item.path
            lines.append(f"  {tag}{where} {item.message} -> fix: {info.hint} "
                         f"(code-quality.md {info.section})")
        if len(result.findings) > MAX_SHOWN:
            lines.append(f"  +{len(result.findings) - MAX_SHOWN} more")
    counts = {status: sum(result.status == status for result in results) for status in ("FAIL", "WARN", "UNKNOWN")}
    lines.append(f"SUMMARY: {counts['FAIL']} FAIL, {counts['WARN']} WARN, {counts['UNKNOWN']} UNKNOWN; "
                 f"{len(allows)} allow(s) in use")
    lines += [f"  ALLOW {allow.path}:{allow.line} {allow.check}{' (file)' if allow.whole_file else ''} — "
              f"{allow.reason}" for allow in allows]
    return lines


def json_report(results: list[CheckResult], allows: list[Allow], strict: bool) -> str:
    report = {
        "tool": "code_quality", "strict": strict,
        "checks": [{"name": result.name, "status": result.status, "detail": result.detail,
                    "section": CHECKS[result.name].section, "hint": CHECKS[result.name].hint,
                    "findings": [asdict(item) for item in result.findings]} for result in results],
        "allows": [asdict(allow) for allow in allows],
        "summary": {status: sum(result.status == status for result in results)
                    for status in ("PASS", "FAIL", "WARN", "UNKNOWN")},
    }
    return json.dumps(report, indent=2, ensure_ascii=False)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="shipped source files or folders")
    parser.add_argument("--exclude", action="append", default=[], help="glob to skip, e.g. 'tests/*' (repeatable)")
    parser.add_argument("--boundary", action="append", default=None, metavar="PATH[::FUNCTION]",
                        help="where `except Exception` is allowed (default agent/runner.py::run_row; repeatable)")
    parser.add_argument("--strict", action="store_true", help="broad_except and public_type_hints WARN -> FAIL")
    parser.add_argument("--json", action="store_true", help="print one JSON report instead of text")
    parser.add_argument("--only", default=",".join(CHECKS), help="comma-separated checks to run (default: all)")
    parser.add_argument("--list-checks", action="store_true", help="print every check and its section, then exit")
    args = parser.parse_args(argv)
    args.only = [name.strip() for name in args.only.split(",") if name.strip()]
    unknown = sorted(set(args.only) - set(CHECKS))
    if unknown:
        parser.error(f"unknown check(s) {unknown}; see --list-checks")
    if not args.paths and not args.list_checks:
        parser.error("give at least one path")
    missing = [path for path in args.paths if not os.path.exists(path)]
    if missing:
        parser.error(f"{missing[0]} does not exist")
    specs = args.boundary or ["agent/runner.py::run_row"]
    args.boundary = [(spec.split("::")[0], spec.split("::")[1] if "::" in spec else None) for spec in specs]
    args.ruff_bin = shutil.which("ruff")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.list_checks:
        print("\n".join(f"{name}\t{info.section}\t{info.hint}" for name, info in CHECKS.items()))
        return 0
    try:
        results, allows = run_checks(args)
    except NoSourcesError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(json_report(results, allows, args.strict) if args.json else "\n".join(text_report(results, allows)))
    return 1 if any(result.status == FAIL for result in results) else 0


if __name__ == "__main__":
    sys.exit(main())
