"""code_quality.py: a negative and a clean control for every check, allows, flags, templates, docs."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import time

import pytest
from conftest import ROOT, SCRIPTS, SKILLS

QUALITY = ROOT / "tests" / "fixtures" / "quality"
GOOD, BAD, ALLOWED = QUALITY / "good_code", QUALITY / "bad_code", QUALITY / "allowed"
JS_BAD, JS_CLEAN = QUALITY / "js" / "bad", QUALITY / "js" / "clean"
BUILD = SKILLS / "hackerrank-orchestrate-build"
DOC = BUILD / "references" / "code-quality.md"
HAS_RUFF = shutil.which("ruff") is not None


def cq(*args, env=None, cwd=None):
    return subprocess.run([sys.executable, "-I", str(SCRIPTS["code_quality"]), *map(str, args)],
                          capture_output=True, text=True, env=env, cwd=cwd or ROOT, timeout=60)


def report(*args, **kwargs):
    proc = cq(*args, "--json", **kwargs)
    return proc, {check["name"]: check for check in json.loads(proc.stdout)["checks"]}


def without_ruff_env():
    """PATH with no ruff on it (python is called by absolute path, so it still runs)."""
    return {**os.environ, "PATH": os.pathsep.join(
        part for part in os.environ.get("PATH", "").split(os.pathsep)
        if part and not (os.path.isfile(os.path.join(part, "ruff")) or os.path.isfile(os.path.join(part, "ruff.exe"))))}


def all_checks():
    return [line.split("\t")[0] for line in cq("--list-checks").stdout.splitlines()]


@pytest.fixture(scope="module")
def bad():
    return report(BAD)


# Which planted file each check must flag in bad_code/, and at what status.
PLANTED = {
    "bare_except": ("agent/bare_except.py", "FAIL"),
    "broad_except": ("agent/broad_except.py", "WARN"),
    "print_calls": ("agent/print_calls.py", "FAIL"),
    "unused_imports": ("agent/unused_imports.py", "FAIL"),
    "public_type_hints": ("agent/public_type_hints.py", "WARN"),
    "banned_names": ("utils.py", "WARN"),
    "too_many_params": ("agent/too_many_params.py", "WARN"),
    "nesting_depth": ("agent/nesting_depth.py", "WARN"),
    "complexity": ("agent/complexity.py", "FAIL"),
    "magic_numbers": ("decide/magic_numbers.py", "WARN"),
    "duplicate_blocks": ("agent/duplicate_b.py", "WARN"),
    "over_abstraction": ("agent/over_abstraction.py", "WARN"),
    "generated_in_source": ("runs", "FAIL"),
    "prompt_literals": ("agent/prompt_literals.py", "WARN"),
    "docstrings": ("decide/docstrings.py", "WARN"),
    "syntax": ("agent/syntax_error.py", "FAIL"),
}


@pytest.mark.parametrize("check", sorted(PLANTED))
def test_negative_control_each_check_flags_its_planted_defect(bad, check):
    proc, checks = bad
    planted, status = PLANTED[check]
    assert checks[check]["status"] == status, checks[check]
    assert any(planted in item["path"] for item in checks[check]["findings"]), checks[check]["findings"]
    assert proc.returncode == 1


def test_clean_control_good_code_is_quiet():
    proc = cq(GOOD)
    assert proc.returncode == 0, proc.stdout
    statuses = {line.split()[0] for line in proc.stdout.splitlines() if not line.startswith(("  ", "SUMMARY"))}
    assert statuses <= {"PASS", "UNKNOWN"}, proc.stdout
    assert "SUMMARY: 0 FAIL, 0 WARN" in proc.stdout


def test_every_check_has_a_planted_defect_or_its_own_test():
    covered = set(PLANTED) | {"ruff", "allows"}  # ruff and allows have dedicated tests below
    assert set(all_checks()) == covered


def test_over_abstraction_finds_each_shape(bad):
    messages = " ".join(item["message"] for item in bad[1]["over_abstraction"]["findings"])
    for shape in ("ToolFactory has 1 implementation", "class Classifier has one public method",
                  "search() only passes its arguments"):
        assert shape in messages, shape


def test_protocol_with_two_implementations_is_not_flagged():
    _, checks = report(GOOD / "agent")
    assert checks["over_abstraction"]["status"] == "PASS"


def test_complexity_between_ten_and_fifteen_is_a_warn(tmp_path):
    body = "".join(f"    if kind == {i}:\n        return {i}\n" for i in range(11))
    (tmp_path / "route.py").write_text(f"def route(kind: int) -> int:\n{body}    return 0\n")
    _, checks = report(tmp_path, "--only", "complexity")
    assert checks["complexity"]["status"] == "WARN"
    assert "complexity 12" in checks["complexity"]["findings"][0]["message"]


def test_elif_chains_do_not_count_as_nesting(tmp_path):
    chain = "".join(f"    {'if' if i == 0 else 'elif'} kind == {i}:\n        return {i}\n" for i in range(8))
    (tmp_path / "chain.py").write_text(f"def pick(kind: int) -> int:\n{chain}    return 0\n")
    _, checks = report(tmp_path, "--only", "nesting_depth")
    assert checks["nesting_depth"]["status"] == "PASS"


def test_loop_comprehension_lambda_and_except_names_are_not_banned(tmp_path):
    (tmp_path / "ok.py").write_text(
        "def total(rows: list[int]) -> int:\n"
        "    for i in rows:\n        pass\n"
        "    try:\n        return sum(x for x in rows) + max(rows, key=lambda v: v)\n"
        "    except ValueError as e:\n        raise ValueError(str(e)) from e\n")
    _, checks = report(tmp_path, "--only", "banned_names")
    assert checks["banned_names"]["status"] == "PASS", checks["banned_names"]


# --- JS / TS (APPROX) --------------------------------------------------------------------------------

JS_PLANTED = {
    "bare_except": "bare_catch.ts", "print_calls": "console_log.ts", "unused_imports": "unused_import.ts",
    "public_type_hints": "untyped_export.ts", "banned_names": "utils.js", "prompt_literals": "long_prompt.ts",
}


@pytest.mark.parametrize("check", sorted(JS_PLANTED))
def test_js_negative_control_is_flagged_and_labelled_approx(check):
    proc, checks = report(JS_BAD)
    hits = [item for item in checks[check]["findings"] if item["path"].endswith(JS_PLANTED[check])]
    assert hits and all(item["approx"] for item in hits), checks[check]
    assert "[APPROX]" in cq(JS_BAD).stdout


def test_js_clean_control_is_quiet():
    proc = cq(JS_CLEAN)
    assert proc.returncode == 0 and "SUMMARY: 0 FAIL, 0 WARN" in proc.stdout, proc.stdout


# --- allows --------------------------------------------------------------------------------------------

def test_allows_with_a_reason_suppress_and_are_listed():
    proc, checks = report(ALLOWED)
    allows = json.loads(proc.stdout)["allows"]
    assert {(allow["check"], allow["whole_file"]) for allow in allows} == {
        ("print_calls", False), ("magic_numbers", True)}
    assert len(allows) == 3
    assert checks["print_calls"]["status"] == "PASS" and checks["magic_numbers"]["status"] == "PASS"
    text = cq(ALLOWED).stdout
    assert "ALLOW tests/fixtures/quality/allowed/agent/runner_allows.py:11 print_calls — CLI progress line" in text


def test_allows_without_reason_or_unknown_or_misplaced_are_rejected():
    _, checks = report(ALLOWED)
    messages = [item["message"] for item in checks["allows"]["findings"]]
    assert checks["allows"]["status"] == "WARN"
    assert any("broad_except`: no reason given" in msg for msg in messages)
    assert any("unknown check `magic_number`" in msg for msg in messages)
    assert any("allow-file must be in the module header" in msg for msg in messages)
    assert any("suppresses nothing" in msg for msg in messages)
    assert checks["broad_except"]["status"] == "WARN"  # the rejected allow suppressed nothing


# --- flags ---------------------------------------------------------------------------------------------

BROAD = ("import logging\n\nlogger = logging.getLogger(__name__)\n\n\n"
         "def {name}(row: str) -> str:\n    try:\n        return row.upper()\n"
         "    except Exception:\n        logger.exception('row_failed')\n        return ''\n")


def test_boundary_exempts_only_the_named_function(tmp_path):
    agent = tmp_path / "agent"
    agent.mkdir()
    (agent / "runner.py").write_text(BROAD.format(name="run_row"))
    (agent / "other.py").write_text(BROAD.format(name="call_tool"))
    _, checks = report(tmp_path, "--only", "broad_except")
    assert [item["path"].rsplit("/", 1)[-1] for item in checks["broad_except"]["findings"]] == ["other.py"]
    _, checks = report(tmp_path, "--only", "broad_except", "--boundary", "agent/other.py::call_tool",
                       "--boundary", "agent/runner.py")
    assert checks["broad_except"]["status"] == "PASS"


def test_reraising_handler_is_not_a_broad_catch(tmp_path):
    (tmp_path / "wrap.py").write_text(BROAD.format(name="call_tool").replace("return ''", "raise"))
    _, checks = report(tmp_path, "--only", "broad_except")
    assert checks["broad_except"]["status"] == "PASS"


def test_strict_upgrades_broad_except_and_type_hints_to_fail(bad):
    assert bad[1]["broad_except"]["status"] == "WARN" and bad[1]["public_type_hints"]["status"] == "WARN"
    proc, checks = report(BAD, "--strict", "--only", "broad_except,public_type_hints")
    assert checks["broad_except"]["status"] == "FAIL" and checks["public_type_hints"]["status"] == "FAIL"
    assert proc.returncode == 1
    no_syntax = ("--exclude", "*syntax_error.py")  # syntax always runs; keep only the two WARN checks
    assert cq(BAD, *no_syntax, "--only", "broad_except,public_type_hints").returncode == 0  # WARN alone exits 0


def test_json_is_valid_and_complete(bad):
    proc, checks = bad
    body = json.loads(proc.stdout)
    assert body["tool"] == "code_quality" and set(body["summary"]) == {"PASS", "FAIL", "WARN", "UNKNOWN"}
    for check in checks.values():
        assert {"name", "status", "detail", "section", "hint", "findings"} <= set(check)
        for item in check["findings"]:
            assert {"check", "path", "line", "message", "level", "approx"} <= set(item)


def test_text_output_caps_findings_and_gives_fix_hints(tmp_path):
    (tmp_path / "noisy.py").write_text("".join(f"def f{i}():\n    print({i})\n" for i in range(14)))
    out = cq(tmp_path, "--only", "print_calls").stdout
    assert out.count("print() outside main()") == 10 and "+4 more" in out
    assert "-> fix: log with logging" in out and "(code-quality.md §5)" in out


@pytest.mark.skipif(not HAS_RUFF, reason="ruff not installed")
def test_running_ruff_leaves_no_cache_in_the_checked_tree(tmp_path):
    shutil.copytree(GOOD, tmp_path / "code")
    assert cq(tmp_path / "code").returncode == 0
    assert not list((tmp_path / "code").rglob(".ruff_cache"))


def test_ruff_missing_is_unknown_not_fail():
    proc = cq(GOOD, env=without_ruff_env())
    assert "UNKNOWN ruff: ruff is not on PATH" in proc.stdout
    assert proc.returncode == 0


@pytest.mark.skipif(not HAS_RUFF, reason="ruff not installed")
def test_ruff_errors_fail(bad):
    assert bad[1]["ruff"]["status"] == "FAIL" and bad[1]["ruff"]["findings"]


def test_print_inside_main_is_allowed(tmp_path):
    (tmp_path / "cli.py").write_text("import sys\n\n\ndef main() -> int:\n    print('ok')\n    return 0\n\n\n"
                                     "if __name__ == '__main__':\n    print('start')\n    sys.exit(main())\n")
    _, checks = report(tmp_path, "--only", "print_calls")
    assert checks["print_calls"]["status"] == "PASS"


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_generated_files_pass_only_when_git_ignored(tmp_path):
    (tmp_path / "code" / "__pycache__").mkdir(parents=True)
    (tmp_path / "code" / "main.py").write_text("X = 1\n")
    (tmp_path / "code" / "out.csv").write_text("a\n")
    _, checks = report(tmp_path / "code", "--only", "generated_in_source")
    assert checks["generated_in_source"]["status"] == "FAIL"  # no repository: presence alone fails
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_text("__pycache__/\n*.csv\n")
    _, checks = report(tmp_path / "code", "--only", "generated_in_source")
    assert checks["generated_in_source"]["status"] == "PASS"
    assert "2 git-ignored generated path(s)" in checks["generated_in_source"]["detail"]


def test_usage_errors_exit_two(tmp_path):
    assert cq(tmp_path).returncode == 2  # no source files is a usage error, never a silent pass
    assert cq(GOOD, "--only", "no_such_check").returncode == 2
    assert "usage" in cq("--help").stdout


def test_runs_fast_on_all_fixtures():
    start = time.monotonic()
    for path in (GOOD, BAD, ALLOWED, JS_BAD, JS_CLEAN):
        cq(path, env=without_ruff_env())
    assert time.monotonic() - start < 2 * 5  # < 2 s per run, five runs


def test_one_run_under_two_seconds():
    start = time.monotonic()
    cq(BAD, env=without_ruff_env())
    assert time.monotonic() - start < 2


# --- templates and docs ------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["config.py.tmpl", "logging_setup.py.tmpl", "test_guarantees.py.tmpl"])
def test_python_templates_parse(name):
    ast.parse((BUILD / "assets" / name).read_text(encoding="utf-8"))


def test_python_templates_pass_code_quality(tmp_path):
    for name in ("config.py.tmpl", "logging_setup.py.tmpl"):
        shutil.copy(BUILD / "assets" / name, tmp_path / name.removesuffix(".tmpl"))
    shutil.copy(BUILD / "assets" / "solution-pyproject.toml", tmp_path / "pyproject.toml")
    proc = cq(tmp_path)
    assert proc.returncode == 0 and "0 WARN" in proc.stdout, proc.stdout


def test_solution_pyproject_holds_ruff_and_pytest_config():
    text = (BUILD / "assets" / "solution-pyproject.toml").read_text(encoding="utf-8")
    assert "line-length = 100" in text and '"SIM", "RUF"' in text and "[tool.pytest.ini_options]" in text
    try:
        import tomllib
    except ModuleNotFoundError:  # Python 3.10
        return
    assert tomllib.loads(text)["tool"]["ruff"]["lint"]["select"] == ["E", "F", "W", "I", "B", "UP", "SIM", "RUF"]


def test_gitignore_template_covers_generated_folders():
    lines = (BUILD / "assets" / "gitignore.tmpl").read_text(encoding="utf-8").splitlines()
    for entry in ("runs/", "cache/", "logs/", "evaluation/*.csv", "__pycache__/", ".venv/", ".env"):
        assert entry in lines, entry
    assert "banked/" not in lines  # banked outputs are committed on purpose


@pytest.mark.parametrize("optimize", [False, True])
def test_guarantee_stubs_fail_until_implemented(tmp_path, optimize):
    (tmp_path / "tests").mkdir()
    shutil.copy(BUILD / "assets" / "test_guarantees.py.tmpl", tmp_path / "tests" / "test_guarantees.py")
    flags = ["-O"] if optimize else []  # -O strips asserts; pytest.fail stubs must still fail
    proc = subprocess.run([sys.executable, *flags, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                          capture_output=True, text=True, cwd=tmp_path, timeout=60)
    assert proc.returncode == 1 and "12 failed" in proc.stdout and "passed" not in proc.stdout, proc.stdout


def test_doc_names_only_real_checks_and_documents_every_check():
    doc = DOC.read_text(encoding="utf-8")
    checks = set(all_checks())
    named = set()
    for line in re.findall(r"\*\*Checked by:\*\*[^\n]*", doc):
        part = line.split("code_quality.py", 1)[1] if "code_quality.py" in line else ""
        named |= set(re.findall(r"`([a-z_]+)`", part.split("code_shape.py")[0].split("interview_drill")[0]))
    rows = [line.split("|") for line in doc.split("## One-screen checklist", 1)[1].splitlines() if line.startswith("|")]
    named |= {name for row in rows[2:] for name in re.findall(r"`([a-z_]+)`", row[4])}
    assert named - checks == set(), sorted(named - checks)
    assert checks - named == set(), sorted(checks - named)


def test_hints_point_to_real_doc_sections():
    doc = DOC.read_text(encoding="utf-8")
    sections = {f"§{number}" for number in re.findall(r"^## (\d+)\. ", doc, re.M)}
    for line in cq("--list-checks").stdout.splitlines():
        name, section, _ = line.split("\t")
        assert section in sections or section in doc, (name, section)


def test_build_skill_links_code_quality_and_stays_short():
    skill = (BUILD / "SKILL.md").read_text(encoding="utf-8")
    assert "references/code-quality.md" in skill and len(skill.splitlines()) <= 200
    for name in ("solution-pyproject.toml", "config.py.tmpl", "logging_setup.py.tmpl",
                 "test_guarantees.py.tmpl", "gitignore.tmpl"):
        assert f"assets/{name}" in skill and (BUILD / "assets" / name).is_file(), name


def test_no_function_over_sixty_lines_in_new_scripts():
    for name in ("code_quality.py", "quality_checks.py"):
        tree = ast.parse((SCRIPTS["code_quality"].parent / name).read_text(encoding="utf-8"))
        long = [node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.end_lineno - node.lineno + 1 > 60]
        assert not long, (name, long)


def test_paths_on_another_windows_drive_do_not_crash(monkeypatch):
    """os.path.relpath raises ValueError across Windows drives (temp dir on C:, checkout on D:)."""
    import importlib.util

    def cross_drive(*_args):
        raise ValueError("path is on mount 'C:', start on mount 'D:'")

    monkeypatch.syspath_prepend(str(SCRIPTS["code_quality"].parent))
    loaded = {}
    for name in ("code_shape", "code_quality"):
        spec = importlib.util.spec_from_file_location(f"_{name}_under_test", SCRIPTS[name])
        loaded[name] = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, spec.name, loaded[name])  # dataclasses look the module up here
        spec.loader.exec_module(loaded[name])
    monkeypatch.setattr(os.path, "relpath", cross_drive)
    target = GOOD / "main.py"
    assert loaded["code_quality"].display_path(target) == target.as_posix()
    assert loaded["code_shape"].portable_relpath(str(target)) == str(target).replace(os.sep, "/")
    assert loaded["code_shape"].files([str(GOOD)], ["tests/*"])
