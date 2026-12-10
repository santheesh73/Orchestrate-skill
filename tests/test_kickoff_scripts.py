"""check_log.py and profile_data.py: clean cases pass, planted defects fail."""

from conftest import FAKE_KEY, run


def test_check_log_valid_passes(starter):
    r = run("check_log", starter / "log_valid.txt", "--fields", "tool,model", "--expect", "tool=Claude Code")
    assert r.returncode == 0, r.stdout
    assert "0 FAIL" in r.stdout


def test_check_log_reads_contract(starter, tmp_path):
    r = run("check_log", starter / "log_valid.txt", "--contract", starter / "docs/CONTRACT.md")
    assert r.returncode == 0, r.stdout


def test_check_log_invalid_catches_each_planted_defect(starter):
    r = run("check_log", starter / "log_invalid.txt", "--fields", "tool,model", "--expect", "tool=Claude Code")
    assert r.returncode == 1
    out = r.stdout
    assert "FAIL values" in out and "model name" in out  # tool=claude-sonnet
    assert "unknown" in out  # model=unknown
    assert "FAIL fields" in out  # second entry lacks model=
    assert "FAIL prompts" in out  # empty prompt block
    assert "FAIL order" in out  # timestamp goes backwards
    assert "FAIL expect" in out


def test_check_log_secret(tmp_path, starter):
    log = tmp_path / "log.txt"
    log.write_text((starter / "log_valid.txt").read_text() + f"\nleaked {FAKE_KEY}\n")
    r = run("check_log", log, "--fields", "tool,model")
    assert r.returncode == 1 and "FAIL secrets" in r.stdout


def test_check_log_model_family_rejected(tmp_path, starter):
    log = tmp_path / "log.txt"
    log.write_text((starter / "log_valid.txt").read_text().replace("model=claude-opus-5-5", "model=opus"))
    r = run("check_log", log, "--fields", "tool,model")
    assert r.returncode == 1 and "family" in r.stdout


def test_check_log_no_entries_and_missing_file(tmp_path):
    empty = tmp_path / "log.txt"
    empty.write_text("just prose\n")
    assert run("check_log", empty).returncode == 1
    assert run("check_log", tmp_path / "absent.txt").returncode == 1


def test_check_log_bad_contract(tmp_path):
    c = tmp_path / "CONTRACT.md"
    c.write_text("no json block here")
    assert run("check_log", "--contract", c).returncode == 2


def test_check_log_hostile_bytes(tmp_path):
    log = tmp_path / "log.txt"
    log.write_bytes(b"## [2026-12-12T09:00:00Z] SESSION START\r\ntool=Claude Code\x00\xff\r\n")
    r = run("check_log", log)
    assert r.returncode in (0, 1) and "Traceback" not in r.stderr


def test_profile_data_clean(starter):
    r = run("profile_data", "--sample", starter / "dataset/sample_tickets.csv",
            "--labels", starter / "dataset/sample_output.csv", "--eval", starter / "dataset/tickets.csv",
            "--id-col", "ticket_id", "--label-col", "decision")
    assert r.returncode == 0, r.stdout
    assert "refund=3" in r.stdout and "escalate=2" in r.stdout
    assert "message" in r.stdout  # missing value in T005 reported


def test_profile_data_duplicate_ids_fail(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("id,x\n1,a\n1,b\n,c\n")
    r = run("profile_data", "--sample", p, "--id-col", "id")
    assert r.returncode == 1 and "duplicates" in r.stdout


def test_profile_data_starter_hints(starter):
    r = run("profile_data", "--starter", starter)
    assert r.returncode == 0
    assert "HINT problem_statement.md" in r.stdout and "HINT AGENTS.md" in r.stdout


def test_profile_data_column_shift_fails(tmp_path, starter):
    e = tmp_path / "eval.csv"
    e.write_text("ticket_id,customer,message\nE1,a,b\n")
    r = run("profile_data", "--sample", starter / "dataset/sample_tickets.csv", "--eval", e, "--id-col", "ticket_id")
    assert r.returncode == 1 and "columns in only one file" in r.stdout


def test_profile_data_unseen_allowed_and_labels_only(starter):
    r = run("profile_data", "--labels", starter / "dataset/sample_output.csv", "--id-col", "ticket_id",
            "--label-col", "decision", "--allowed", "decision=refund|deny|escalate|partial")
    assert r.returncode == 0 and "absent from samples: ['partial']" in r.stdout


def test_profile_data_hint_cap(starter):
    r = run("profile_data", "--starter", starter, "--max-hints", "1")
    assert r.stdout.count("HINT ") == 2 and "more lines not shown" in r.stdout
