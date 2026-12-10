"""evals/ files are well-formed and meet the minimum counts."""

import json

from conftest import ROOT, SKILLS


def test_trigger_evals_shape():
    data = json.loads((ROOT / "evals" / "triggers.json").read_text())
    pos = [x for x in data if x["should_trigger"]]
    neg = [x for x in data if not x["should_trigger"]]
    assert len(pos) >= 10 and len(neg) >= 5
    assert all(x["skill"] == "hackerrank-orchestrate" for x in data)


def test_behavior_scenarios_name_real_things():
    data = json.loads((ROOT / "evals" / "behavior.json").read_text())
    assert len(data) >= 3
    for case in data:
        assert case["expected_first_actions"] and case["must_not"]
        for ref in case.get("references", []):
            assert (SKILLS / ref).exists(), ref
