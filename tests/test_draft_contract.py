"""draft_contract.py: the drafted block is accepted by preflight; mismatches still fail; CONTRACT.md is never written."""

import csv
import json
import re

from conftest import run


def draft(starter, tmp_path, *extra):
    out = tmp_path / "docs" / "CONTRACT.draft.md"
    r = run("draft_contract", "--labels", "dataset/sample_output.csv", "--input", "dataset/sample_tickets.csv",
            "--statement", "problem_statement.md", "--out", out, *extra, cwd=starter)
    return r, out


def block(path):
    return json.loads(re.search(r"```json contract\s*\n(.*?)\n```", path.read_text(), re.S).group(1))


def test_draft_parses_and_preflight_accepts_good_output(starter, tmp_path):
    r, out = draft(starter, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    spec = block(out)
    assert spec["columns"] == ["ticket_id", "decision", "evidence_ids", "justification"]
    assert spec["id_column"] == "ticket_id" and sorted(spec["enums"]["decision"]) == ["deny", "escalate", "refund"]
    assert spec["log_path"] == "TODO" and spec["log_fields"] == ["TODO"]
    text = out.read_text()
    assert "INFERRED" in text and "observed in sample, confirm against the statement" in text
    assert "one output row per input row (6 input rows" in text and "Id unique in sample output: yes" in text
    pf = run("preflight", "--contract", out, "runs/output_good.csv", cwd=starter)
    assert pf.returncode == 0 and "0 FAIL" in pf.stdout, pf.stdout


def test_negative_control_column_order_mismatch(starter, tmp_path):
    _, out = draft(starter, tmp_path)
    rows = list(csv.reader((starter / "runs/output_good.csv").open(encoding="utf-8")))
    swapped = tmp_path / "swapped.csv"
    with swapped.open("w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([[r[1], r[0], r[2], r[3]] for r in rows])
    pf = run("preflight", "--contract", out, swapped, cwd=starter)
    assert pf.returncode == 1 and "FAIL header" in pf.stdout, pf.stdout


def test_statement_values_unseen_in_sample_are_added(starter, tmp_path):
    stmt = tmp_path / "statement.md"
    stmt.write_text("Columns: `ticket_id`, `decision`, `justification`.\n"
                    "- `decision` is one of `refund`, `deny`, `escalate`, `partial`.\n")
    out = tmp_path / "d.md"
    r = run("draft_contract", "--labels", "dataset/sample_output.csv", "--statement", stmt, "--out", out, cwd=starter)
    assert r.returncode == 0
    assert "partial" in block(out)["enums"]["decision"] and "ticket_id" not in block(out)["enums"]["decision"]
    assert "statement also lists ['partial'] (not seen in sample)" in out.read_text()


def test_never_writes_contract_md_or_replaces_a_draft(starter, tmp_path):
    target = tmp_path / "docs" / "CONTRACT.md"
    r = run("draft_contract", "--labels", "dataset/sample_output.csv", "--out", target, cwd=starter)
    assert r.returncode == 2 and not target.exists()
    _, out = draft(starter, tmp_path)
    out.write_text("my edits\n")
    again, _ = draft(starter, tmp_path)
    assert again.returncode == 2 and out.read_text() == "my edits\n"
    forced, _ = draft(starter, tmp_path, "--force")
    assert forced.returncode == 0 and "json contract" in out.read_text()


def test_no_rows_is_unknown(tmp_path):
    empty = tmp_path / "labels.csv"
    empty.write_text("id,label\n")
    r = run("draft_contract", "--labels", empty, "--out", tmp_path / "d.md")
    assert r.returncode == 1 and "UNKNOWN" in r.stdout and not (tmp_path / "d.md").exists()
