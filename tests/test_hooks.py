"""Enforcement kit: the Stop gate, the code-shape hook, the settings template and the installer."""

import json
import os
import shutil
import subprocess
import sys
import time

import pytest
from conftest import SKILLS, STARTER, run

KIT = SKILLS / "hackerrank-orchestrate-kickoff" / "assets" / "claude"
GATE = KIT / "hooks" / "hook_gate.py"
SHAPE = KIT / "hooks" / "hook_code_shape.py"


def hook(script, project, event, skill_dir=SKILLS, home=None):
    env = {k: v for k, v in os.environ.items() if k not in ("ORCHESTRATE_SKILL_DIR", "CLAUDE_PROJECT_DIR")}
    env.update(CLAUDE_PROJECT_DIR=str(project), HOME=str(home or project), USERPROFILE=str(home or project))
    if skill_dir is not None:
        env["ORCHESTRATE_SKILL_DIR"] = str(skill_dir)
    return subprocess.run([sys.executable, "-I", str(script)], input=json.dumps(event), capture_output=True,
                          text=True, env=env, cwd=project, timeout=30)


@pytest.fixture
def project(tmp_path):
    p = tmp_path / "repo"
    shutil.copytree(STARTER, p)
    shutil.copy(p / "log_valid.txt", p / "log.txt")
    shutil.copy(p / "runs" / "output_good.csv", p / "output.csv")
    return p


STOP = {"hook_event_name": "Stop", "stop_hook_active": False}


def test_stop_hook_active_exits_zero_even_when_broken(project):
    shutil.copy(project / "log_invalid.txt", project / "log.txt")
    r = hook(GATE, project, {**STOP, "stop_hook_active": True})
    assert r.returncode == 0 and r.stderr == ""


def test_empty_repo_never_blocks(tmp_path):
    r = hook(GATE, tmp_path, STOP)
    assert r.returncode == 0 and r.stderr == ""


def test_valid_log_and_csv_pass_fast(project):
    start = time.monotonic()
    r = hook(GATE, project, STOP)
    assert r.returncode == 0, r.stderr
    assert time.monotonic() - start < 3


def test_invalid_log_blocks_with_readable_message(project):
    shutil.copy(project / "log_invalid.txt", project / "log.txt")
    r = hook(GATE, project, STOP)
    assert r.returncode == 2
    lines = r.stderr.splitlines()
    assert lines[0] == "Orchestrate gate: log check FAILED, so this turn cannot end yet."
    assert sum(ln.startswith("  FAIL") for ln in lines) == 3 and "more FAIL lines" in r.stderr
    assert "Reproduce: python3 " in r.stderr and "check_log.py --contract docs/CONTRACT.md" in r.stderr


def test_bad_csv_blocks(project):
    shutil.copy(project / "runs" / "output_bad.csv", project / "output.csv")
    r = hook(GATE, project, STOP)
    assert r.returncode == 2 and "output preflight FAILED" in r.stderr and "preflight.py" in r.stderr


def test_no_output_csv_checks_log_only(project):
    (project / "output.csv").unlink()
    assert hook(GATE, project, STOP).returncode == 0


def test_gate_off_skips_checks(project):
    shutil.copy(project / "log_invalid.txt", project / "log.txt")
    (project / "docs" / ".gate-off").write_text("emergency\n")
    r = hook(GATE, project, STOP)
    assert r.returncode == 0 and "gate is OFF" in r.stderr


def test_missing_scripts_warn_but_never_block(project, tmp_path):
    shutil.copy(project / "log_invalid.txt", project / "log.txt")
    empty = tmp_path / "nothing"
    empty.mkdir()
    r = hook(GATE, project, STOP, skill_dir=empty, home=empty)
    assert r.returncode == 0 and "not found" in r.stderr


def test_skill_dir_from_contract(project, tmp_path):
    contract = project / "docs" / "CONTRACT.md"
    contract.write_text(contract.read_text().replace('"log_path"', f'"skill_dir": {json.dumps(str(SKILLS))}, "log_path"'))
    shutil.copy(project / "log_invalid.txt", project / "log.txt")
    empty = tmp_path / "home"
    empty.mkdir()
    assert hook(GATE, project, STOP, skill_dir=None, home=empty).returncode == 2


def test_code_shape_hook_warns_on_long_function_and_never_blocks(project):
    src = project / "code" / "long.py"
    src.write_text("def f(x):\n" + "".join(f"    x = x + {i}\n" for i in range(70)) + "    return x\n")
    r = hook(SHAPE, project, {"tool_name": "Write", "tool_input": {"file_path": str(src)}})
    assert r.returncode == 0
    note = json.loads(r.stdout)["hookSpecificOutput"]
    assert note["hookEventName"] == "PostToolUse" and "FAIL functions" in note["additionalContext"]


def test_code_shape_hook_also_reports_cheap_quality_checks_and_never_blocks(project):
    src = project / "code" / "agent" / "trace.py"
    src.write_text("import json\n\n\ndef trace(row):\n    try:\n        print(row)\n    except:\n        pass\n")
    r = hook(SHAPE, project, {"tool_name": "Write", "tool_input": {"file_path": str(src)}})
    assert r.returncode == 0
    note = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
    for line in ("FAIL bare_except", "FAIL print_calls", "FAIL unused_imports", "WARN public_type_hints"):
        assert line in note, line
    assert "complexity" not in note and "docstrings" not in note  # only the four cheap per-file checks


def test_code_shape_hook_is_silent_on_a_clean_file(project):
    src = project / "code" / "agent" / "clean.py"
    src.write_text("def total(amounts: list[int]) -> int:\n    return sum(amounts)\n")
    r = hook(SHAPE, project, {"tool_name": "Edit", "tool_input": {"file_path": str(src)}})
    assert r.returncode == 0 and r.stdout == ""


def test_code_shape_hook_ignores_tests_and_non_source(project):
    (project / "tests").mkdir()
    long = "def f(x):\n" + "".join(f"    x = x + {i}\n" for i in range(70))
    (project / "tests" / "t.py").write_text(long)
    (project / "notes.md").write_text(long)
    for path in (project / "tests" / "t.py", project / "notes.md"):
        r = hook(SHAPE, project, {"tool_name": "Edit", "tool_input": {"file_path": str(path)}})
        assert r.returncode == 0 and r.stdout == ""


def test_settings_template():
    data = json.loads((KIT / "settings.json").read_text())
    deny = data["permissions"]["deny"]
    for rule in ("Edit(AGENTS.md)", "Read(./.env)", "Read(./.env.*)", "Read(!.env.example)",
                 "Edit(./.env.*)", "Bash(rm -rf banked*)"):
        assert rule in deny, rule
    assert deny.index("Read(!.env.example)") > deny.index("Read(./.env.*)")  # a ! rule only carves from rules before it
    assert "hook_code_shape.py" in json.dumps(data["hooks"]["PostToolUse"])
    assert "matcher" not in data["hooks"]["Stop"][0] and "hook_gate.py" in json.dumps(data["hooks"]["Stop"])


def test_installer_fresh_then_idempotent(tmp_path):
    r = run("install_enforcement", tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    for rel in ("settings.json", "hooks/hook_gate.py", "hooks/hook_code_shape.py"):
        assert (tmp_path / ".claude" / rel).is_file(), rel
    again = run("install_enforcement", tmp_path)
    assert "already up to date" in again.stdout


def test_installer_merges_and_keeps_user_hooks(tmp_path):
    claude = tmp_path / ".claude"
    claude.mkdir()
    mine = {"model": "keep-me", "permissions": {"deny": ["Read(./secrets/**)"], "allow": ["Bash(make test)"]},
            "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}
    (claude / "settings.json").write_text(json.dumps(mine))
    dry = run("install_enforcement", tmp_path, "--dry-run")
    assert dry.returncode == 0 and "+      \"Edit(AGENTS.md)\"," in dry.stdout
    assert json.loads((claude / "settings.json").read_text()) == mine  # dry run wrote nothing
    assert run("install_enforcement", tmp_path).returncode == 0
    merged = json.loads((claude / "settings.json").read_text())
    assert merged["model"] == "keep-me" and merged["permissions"]["allow"] == ["Bash(make test)"]
    assert merged["permissions"]["deny"][0] == "Read(./secrets/**)" and "Edit(AGENTS.md)" in merged["permissions"]["deny"]
    commands = json.dumps(merged["hooks"]["Stop"])
    assert "echo mine" in commands and "hook_gate.py" in commands
    assert json.loads((claude / "settings.json.bak").read_text()) == mine


def test_installer_keeps_differing_hook_file_and_rejects_bad_json(tmp_path):
    hooks = tmp_path / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    (hooks / "hook_gate.py").write_text("# my own\n")
    r = run("install_enforcement", tmp_path)
    assert "UNKNOWN hooks/hook_gate.py" in r.stdout and (hooks / "hook_gate.py").read_text() == "# my own\n"
    (tmp_path / ".claude" / "settings.json").write_text("{not json")
    bad = run("install_enforcement", tmp_path)
    assert bad.returncode == 1 and (tmp_path / ".claude" / "settings.json").read_text() == "{not json"


def test_installer_reports_installed_then_present(tmp_path):
    first = run("install_enforcement", tmp_path)
    assert "PASS agents/judge.md: installed" in first.stdout
    assert "PASS agents/judge.md: already present" in run("install_enforcement", tmp_path).stdout


def test_hooks_have_help():
    for script in (GATE, SHAPE):
        r = subprocess.run([sys.executable, "-I", str(script), "--help"], capture_output=True, text=True, timeout=30)
        assert r.returncode == 0 and "hook" in r.stdout.lower()
