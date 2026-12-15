"""December-edition checks: evaluation reports, transcript archives, sqlite profile, wire format."""

import json
import sqlite3
import zipfile

from conftest import FAKE_KEY, run

IDS = ["case_001", "case_002", "case_003"]
REASON = "retrieved the brief and the in-scope delivery rows, and the plan stayed within the spend limit"
USAGE = """# Usage report
Providers and models: provider-a / model-x (all calls). Requests: 3
Model calls: 9. Input tokens: 9000. Output tokens: 1500. Total tokens: 10500.
Average tokens per request: 3500. Estimated total cost: $0.42. Estimated cost per request: $0.14.
"""


def cases(tmp_path):
    path = tmp_path / "requests.csv"
    path.write_text("case_id,text\n" + "".join(f"{i},x\n" for i in IDS))
    return path


def evaluation(tmp_path, ids=IDS, text=REASON):
    path = tmp_path / "evaluation.md"
    path.write_text("# Evaluation\n\n| case | verdict | reason |\n|---|---|---|\n"
                    + "".join(f"| {i} | pass | {text} |\n" for i in ids))
    return path


def usage(tmp_path, text=USAGE):
    path = tmp_path / "usage_report.md"
    path.write_text(text)
    return path


def check(tmp_path, *extra, ev=None, us=None):
    return run("check_evaluation", "--cases", cases(tmp_path), "--evaluation", ev or evaluation(tmp_path),
               "--usage", us or usage(tmp_path), *extra)


# --- check_evaluation ------------------------------------------------------------------------------

def test_clean_reports_pass(tmp_path):
    r = check(tmp_path)
    assert r.returncode == 0, r.stdout
    assert "PASS verdicts: 3 scored cases" in r.stdout and "PASS usage_count" in r.stdout


def test_missing_verdict_fails(tmp_path):
    r = check(tmp_path, ev=evaluation(tmp_path, ids=IDS[:2]))
    assert r.returncode == 1 and "FAIL verdicts" in r.stdout and "case_003" in r.stdout


def test_two_verdicts_for_one_case_fail(tmp_path):
    r = check(tmp_path, ev=evaluation(tmp_path, ids=[*IDS, "case_002"]))
    assert r.returncode == 1 and "more than one entry 1" in r.stdout


def test_verdict_without_a_reason_fails(tmp_path):
    r = check(tmp_path, ev=evaluation(tmp_path, text="ok"))
    assert r.returncode == 1 and "no reason 3" in r.stdout


def test_headings_and_list_items_count_as_entries(tmp_path):
    body = "".join(f"## {i}: pass. {REASON}\n" for i in IDS[:2]) + f"- {IDS[2]} - fail: {REASON}\n"
    ev = tmp_path / "evaluation.md"
    ev.write_text(body)
    assert check(tmp_path, ev=ev).returncode == 0


def test_usage_missing_fields_fail(tmp_path):
    r = check(tmp_path, us=usage(tmp_path, "# Usage\nProviders and models: a. Requests: 3\n"))
    assert r.returncode == 1 and "FAIL usage_fields" in r.stdout and "total tokens" in r.stdout


def test_usage_request_count_must_match(tmp_path):
    r = check(tmp_path, us=usage(tmp_path, USAGE.replace("Requests: 3", "Requests: 500")))
    assert r.returncode == 1 and "FAIL usage_count" in r.stdout


def test_usage_without_a_count_is_unknown_not_fail(tmp_path):
    r = check(tmp_path, us=usage(tmp_path, USAGE.replace(" Requests: 3", "")))
    assert r.returncode == 0 and "UNKNOWN usage_count" in r.stdout


def test_secret_and_placeholder_fail(tmp_path):
    r = check(tmp_path, us=usage(tmp_path, USAGE + f"key: {FAKE_KEY}\nTBD notes\n"))
    assert r.returncode == 1 and "FAIL secrets" in r.stdout and "FAIL placeholders" in r.stdout


def test_output_rows_must_match_cases(tmp_path):
    good = tmp_path / "output.csv"
    good.write_text("case_id,x\n" + "".join(f"{i},1\n" for i in IDS))
    assert "PASS output_rows" in check(tmp_path, "--output", good).stdout
    short = tmp_path / "short.csv"
    short.write_text("case_id,x\ncase_001,1\n")
    r = check(tmp_path, "--output", short)
    assert r.returncode == 1 and "FAIL output_rows" in r.stdout


# --- package_transcript ----------------------------------------------------------------------------

def repo_with_traces(tmp_path):
    (tmp_path / "log.txt").write_text("## 2026-12-12T10:00:00Z SESSION START\n")
    trace = tmp_path / "agent-trace" / "claude-code"
    trace.mkdir(parents=True)
    (trace / "session.jsonl").write_text('{"role": "user"}\n')
    return tmp_path


def test_transcript_builds_with_the_two_root_entries(tmp_path):
    repo = repo_with_traces(tmp_path)
    r = run("package_transcript", "--repo", repo)
    assert r.returncode == 0 and "TRANSCRIPT BUILT" in r.stdout, r.stdout
    with zipfile.ZipFile(repo / "chat_transcript.zip") as outer:
        assert sorted(outer.namelist()) == ["agent-trace.zip", "log.txt"]
    with zipfile.ZipFile(repo / "agent-trace.zip") as inner:
        assert inner.namelist() == ["agent-trace/claude-code/session.jsonl"]


def test_transcript_check_only_writes_nothing(tmp_path):
    repo = repo_with_traces(tmp_path)
    r = run("package_transcript", "--repo", repo, "--check-only")
    assert r.returncode == 0 and "BUILT" not in r.stdout
    assert not (repo / "chat_transcript.zip").exists()


def test_transcript_planted_defects_each_fail(tmp_path):
    repo = repo_with_traces(tmp_path)
    (repo / "agent-trace" / "claude-code" / "auth.json").write_text("{}")
    (repo / "agent-trace" / "loose.jsonl").write_text("{}\n")
    (repo / "agent-trace" / "claude-code" / "leak.jsonl").write_text(f"token {FAKE_KEY}\n")
    r = run("package_transcript", "--repo", repo)
    assert r.returncode == 1
    for name in ("FAIL traces", "FAIL no_auth_files", "FAIL secrets"):
        assert name in r.stdout
    assert not (repo / "chat_transcript.zip").exists()


def test_transcript_needs_log_and_traces(tmp_path):
    r = run("package_transcript", "--repo", tmp_path)
    assert r.returncode == 1 and "FAIL log" in r.stdout and "FAIL traces" in r.stdout
    (tmp_path / "log.txt").write_text("\n")
    assert "is empty" in run("package_transcript", "--repo", tmp_path).stdout


def test_transcript_refuses_to_overwrite_without_force(tmp_path):
    repo = repo_with_traces(tmp_path)
    assert run("package_transcript", "--repo", repo).returncode == 0
    again = run("package_transcript", "--repo", repo)
    assert again.returncode == 1 and "FAIL no_overwrite" in again.stdout
    assert run("package_transcript", "--repo", repo, "--force").returncode == 0


# --- profile_sqlite --------------------------------------------------------------------------------

def make_db(path, table, columns, rows):
    con = sqlite3.connect(path)
    con.execute(f"CREATE TABLE {table} ({', '.join(columns)})")
    con.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * len(columns))})", rows)
    con.commit()
    con.close()


def test_profile_sqlite_lists_tables_and_join_keys(tmp_path):
    make_db(tmp_path / "ads.sqlite", "ads", ["ad_id", "headline"], [("a1", "Order now"), ("a2", "Save")])
    make_db(tmp_path / "delivery.sqlite", "delivery", ["ad_id", "impressions"], [("a1", 100)])
    (tmp_path / "media" / "x").mkdir(parents=True)
    (tmp_path / "media" / "x" / "one.jpg").write_bytes(b"jpg")
    before = (tmp_path / "ads.sqlite").read_bytes()
    r = run("profile_sqlite", tmp_path, "--media")
    assert r.returncode == 0, r.stdout
    assert "ads.sqlite:ads: 2 rows; columns ['ad_id', 'headline']" in r.stdout
    assert "PASS join_key: ad_id appears in 2 tables" in r.stdout
    assert "'.jpg': 1" in r.stdout
    assert (tmp_path / "ads.sqlite").read_bytes() == before  # opened read-only


def test_profile_sqlite_reports_a_broken_database(tmp_path):
    (tmp_path / "broken.sqlite").write_text("this is not a database")
    r = run("profile_sqlite", tmp_path)
    assert r.returncode == 1 and "FAIL broken.sqlite" in r.stdout


def test_profile_sqlite_without_databases_is_unknown(tmp_path):
    r = run("profile_sqlite", tmp_path)
    assert r.returncode == 0 and "UNKNOWN databases" in r.stdout


# --- preflight wire format -------------------------------------------------------------------------

def wire(tmp_path, body, **extra):
    spec = {"columns": ["case_id", "items_json"], "id_column": "case_id", "json_columns": {"items_json": "array"},
            "json_compact": True, "line_endings": "LF", **extra}
    contract = tmp_path / "CONTRACT.md"
    contract.write_text("```json contract\n" + json.dumps(spec) + "\n```\n")
    out = tmp_path / "output.csv"
    out.write_bytes(body)
    return run("preflight", out, "--contract", contract)


COMPACT = b'case_id,items_json\ncase_001,"[{""ad"":""a1"",""usd"":50.5}]"\n'


def test_compact_lf_output_passes(tmp_path):
    r = wire(tmp_path, COMPACT)
    assert "PASS compact.items_json" in r.stdout and "PASS line_endings" in r.stdout


def test_spaced_json_fails_compact_check(tmp_path):
    spaced = b'case_id,items_json\ncase_001,"[{""ad"": ""a1"", ""usd"": 50.5}]"\n'
    r = wire(tmp_path, spaced)
    assert r.returncode == 1 and "FAIL compact.items_json" in r.stdout


def test_crlf_fails_line_endings_check(tmp_path):
    r = wire(tmp_path, COMPACT.replace(b"\n", b"\r\n"))
    assert r.returncode == 1 and "FAIL line_endings" in r.stdout


def test_wire_checks_are_off_unless_the_contract_asks(tmp_path):
    r = wire(tmp_path, COMPACT.replace(b"\n", b"\r\n"), json_compact=False, line_endings="any")
    assert "line_endings" not in r.stdout and "compact." not in r.stdout
