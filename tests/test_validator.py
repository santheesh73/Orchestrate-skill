"""tools/validate_skills.py: the real repo passes; a planted broken skill fails each rule."""

import subprocess
import sys

from conftest import ROOT

VALIDATOR = ROOT / "tools" / "validate_skills.py"


def validate(root):
    return subprocess.run([sys.executable, "-I", str(VALIDATOR), str(root)], capture_output=True, text=True)


def test_repo_passes():
    r = validate(ROOT)
    assert r.returncode == 0, r.stdout


def test_planted_defects_fail(tmp_path):
    skill = tmp_path / "skills" / "broken-skill"
    (skill / "scripts").mkdir(parents=True)
    body = "\n".join(["line"] * 205)
    (skill / "SKILL.md").write_text(
        f"---\nname: wrong-name\ndescription: {'x' * 1100}\n---\nSee references/missing.md\n{body}\n")
    (skill / "scripts" / "s.py").write_text("import requests\n")
    (tmp_path / "README.md").write_text("[gone](docs/nowhere.md)\n")
    r = validate(tmp_path)
    assert r.returncode == 1
    for needle in ("FAIL broken-skill: name=", "FAIL broken-skill: description 1100",
                   "FAIL broken-skill: SKILL.md", "FAIL broken-skill: missing", "FAIL broken links",
                   "FAIL non-stdlib imports"):
        assert needle in r.stdout, needle


def test_missing_frontmatter(tmp_path):
    skill = tmp_path / "skills" / "bare"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("# no frontmatter\n")
    r = validate(tmp_path)
    assert r.returncode == 1 and "missing YAML frontmatter" in r.stdout


def test_agent_checks(tmp_path):
    agents = tmp_path / "skills" / "x-skill" / "assets" / "claude" / "agents"
    agents.mkdir(parents=True)
    (tmp_path / "skills" / "x-skill" / "SKILL.md").write_text("---\nname: x-skill\ndescription: d\n---\nbody\n")
    (agents / "ok.md").write_text("---\nname: ok\ndescription: reads\ntools: Read, Grep, Glob, Bash\n---\nbody\n")
    (agents / "writer.md").write_text("---\nname: writer\ndescription: edits\ntools: Read, Edit\n---\nbody\n")
    (agents / "notools.md").write_text("---\nname: notools\ndescription: inherits everything\n---\nbody\n")
    r = validate(tmp_path)
    assert "PASS agent ok.md: read-only" in r.stdout
    assert "FAIL agent writer.md: write-capable tools ['Edit']" in r.stdout
    assert "FAIL agent notools.md: no tools" in r.stdout and r.returncode == 1
