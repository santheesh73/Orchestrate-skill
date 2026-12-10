"""The prompt pack names only scripts and agents that exist, and explains every placeholder it uses."""

import re

from conftest import SKILLS

PROMPTS = SKILLS / "hackerrank-orchestrate" / "references" / "prompts.md"
AGENTS = SKILLS / "hackerrank-orchestrate-kickoff" / "assets" / "claude" / "agents"


def text():
    return PROMPTS.read_text(encoding="utf-8")


def test_every_named_script_exists():
    names = set(re.findall(r"\b([a-z_]+\.py)\b", text()))
    scripts = {p.name for p in SKILLS.glob("*/scripts/*.py")}
    solution_files = {"engine.py", "gate.py", "csv_writer.py", "rules.py", "main.py"}  # the participant's code, not ours
    missing = sorted(names - scripts - solution_files)
    assert not missing, missing
    assert {"check_log.py", "preflight.py", "noise_floor.py", "rerun_diff.py", "package_submission.py"} <= names


def test_every_named_agent_exists():
    named = set(re.findall(r"\bthe (\w+) agent\b", text()))
    assert named == {"adversary", "simplifier", "judge"}, named
    for name in named:
        assert (AGENTS / f"{name}.md").is_file(), name


def test_every_named_reference_exists():
    for ref in set(re.findall(r"(hackerrank-orchestrate-[a-z-]+/references/[a-z-]+\.md)", text())):
        assert (SKILLS / ref).is_file(), ref


def test_every_placeholder_is_explained():
    body = text()
    table = body.split("## Placeholders", 1)[1].split("## 01", 1)[0]
    explained = set(re.findall(r"`(<[^>`]+>)`", table))
    used = set(re.findall(r"<[a-zA-Z][a-zA-Z0-9 :]*>", body.split("## 01", 1)[1]))
    missing = sorted(used - explained)
    assert not missing, missing


def test_twelve_prompts_each_with_a_follow_up():
    body = text()
    assert len(re.findall(r"^## \d\d ", body, re.M)) == 12
    assert body.count("Good follow-up if it goes wrong:") == 12
