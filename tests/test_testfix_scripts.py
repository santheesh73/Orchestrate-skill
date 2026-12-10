"""test-fix scripts: each has a clean case that passes and a planted defect it must catch."""

import csv

from conftest import FAKE_KEY, run


def contract_args(starter):
    return ["--contract", starter / "docs/CONTRACT.md", "--inputs", starter / "dataset/sample_tickets.csv"]


# preflight -------------------------------------------------------------------

def test_preflight_clean(starter):
    r = run("preflight", starter / "runs/output_good.csv", *contract_args(starter))
    assert r.returncode == 0, r.stdout


def test_preflight_planted_defects(starter):
    r = run("preflight", starter / "runs/output_bad.csv", *contract_args(starter))
    assert r.returncode == 1
    for check in ("FAIL header", "FAIL ids", "FAIL enums", "FAIL justification"):
        assert check in r.stdout, check
    assert "T005" in r.stdout and "T002" in r.stdout  # missing and duplicated ids named


def test_preflight_flags_flags_without_contract(tmp_path):
    out = tmp_path / "o.csv"
    out.write_text("id,d\n1,x\n")
    r = run("preflight", out, "--columns", "id,d", "--id-col", "id", "--enum", "d=x|y")
    assert r.returncode == 0, r.stdout


def test_preflight_hostile_csv(tmp_path):
    out = tmp_path / "o.csv"
    out.write_bytes(b'\xef\xbb\xbfid,d\r1,"multi\nline"\r2,' + b"x" * 200_000 + b"\r")
    r = run("preflight", out, "--columns", "id,d")
    assert "Traceback" not in r.stderr and "BOM" in r.stdout


def test_preflight_ragged_and_bad_encoding(tmp_path):
    ragged = tmp_path / "r.csv"
    ragged.write_text("id,d\n1\n")
    assert run("preflight", ragged, "--columns", "id,d").returncode == 1
    latin = tmp_path / "l.csv"
    latin.write_bytes(b"id,d\n1,caf\xe9\n")
    r = run("preflight", latin, "--columns", "id,d")
    assert r.returncode == 1 and "Traceback" not in r.stderr


# score_sample ------------------------------------------------------------------

def test_score_sample_perfect(starter):
    r = run("score_sample", starter / "runs/output_good.csv", starter / "dataset/sample_output.csv",
            "--id-col", "ticket_id", "--field", "decision")
    assert r.returncode == 0 and "6/6" in r.stdout


def test_score_sample_errors_and_wrong_out(starter, tmp_path):
    wrong = tmp_path / "wrong.csv"
    r = run("score_sample", starter / "runs/run_b.csv", starter / "dataset/sample_output.csv",
            "--id-col", "ticket_id", "--field", "decision", "--wrong-out", wrong)
    assert r.returncode == 0 and "5/6" in r.stdout
    rows = list(csv.DictReader(wrong.open()))
    assert [x["id"] for x in rows] == ["T003"]


def test_score_sample_missing_ids_fail(starter):
    r = run("score_sample", starter / "runs/output_bad.csv", starter / "dataset/sample_output.csv",
            "--id-col", "ticket_id", "--field", "decision")
    assert r.returncode == 1 and "missing" in r.stdout


# rerun_diff -------------------------------------------------------------------

def test_rerun_diff_identical(starter):
    r = run("rerun_diff", starter / "runs/output_good.csv", starter / "runs/output_good.csv", "--id-col", "ticket_id")
    assert r.returncode == 0 and "0/6 rows changed" in r.stdout


def test_rerun_diff_broke_rule(starter):
    # run_a -> run_b: T002 fixed, T003 broke, T006 fixed
    r = run("rerun_diff", starter / "runs/run_a.csv", starter / "runs/run_b.csv", "--id-col", "ticket_id",
            "--labels", starter / "dataset/sample_output.csv", "--field", "decision", "--ignore", "justification")
    assert r.returncode == 1
    assert "FIXED: 2" in r.stdout and "BROKE: 1 ['T003']" in r.stdout
    ok = run("rerun_diff", starter / "runs/run_a.csv", starter / "runs/run_b.csv", "--id-col", "ticket_id",
             "--labels", starter / "dataset/sample_output.csv", "--field", "decision", "--max-broke", "1")
    assert ok.returncode == 0


def test_rerun_diff_id_mismatch(starter):
    r = run("rerun_diff", starter / "runs/output_good.csv", starter / "runs/output_bad.csv", "--id-col", "ticket_id")
    assert r.returncode == 1 and "FAIL ids" in r.stdout


# noise_floor ------------------------------------------------------------------

def test_noise_floor_counts_flips(starter):
    r = run("noise_floor", starter / "runs/run_a.csv", starter / "runs/run_b.csv", "--id-col", "ticket_id",
            "--field", "decision")
    assert r.returncode == 0 and "NOISE_FLOOR: 3/6" in r.stdout


def test_noise_floor_zero_when_identical(starter):
    r = run("noise_floor", starter / "runs/run_a.csv", starter / "runs/run_a.csv", "--id-col", "ticket_id",
            "--field", "decision")
    assert "NOISE_FLOOR: 0/6" in r.stdout


def test_noise_floor_needs_two_and_same_ids(starter):
    assert run("noise_floor", starter / "runs/run_a.csv", "--id-col", "ticket_id", "--field", "decision").returncode == 1
    r = run("noise_floor", starter / "runs/run_a.csv", starter / "runs/output_bad.csv", "--id-col", "ticket_id",
            "--field", "decision")
    assert r.returncode == 1


# coupling_scan ------------------------------------------------------------------

def test_coupling_scan_clean(starter):
    r = run("coupling_scan", "--data", starter / "dataset/sample_tickets.csv", "--code", starter / "code",
            "--spec", starter / "problem_statement.md")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "SUMMARY PASS" in r.stdout


def test_coupling_scan_catches_sample_literal(starter):
    r = run("coupling_scan", "--data", starter / "dataset/sample_tickets.csv", "--code", starter / "bad_code",
            "--spec", starter / "problem_statement.md")
    assert r.returncode == 1 and "Ana Lopez" in r.stdout


# code_shape -------------------------------------------------------------------

def test_code_shape_clean(starter):
    r = run("code_shape", starter / "code")
    assert r.returncode == 0, r.stdout


def test_code_shape_planted_defects(starter):
    r = run("code_shape", starter / "bad_code")
    assert r.returncode == 1
    for check in ("FAIL functions", "FAIL todos", "FAIL commented", "FAIL abs_paths"):
        assert check in r.stdout, check


def test_code_shape_secret_and_size(tmp_path):
    (tmp_path / "a.py").write_text(f'KEY = "{FAKE_KEY}"\n' + "x = 1\n" * 50)
    r = run("code_shape", tmp_path, "--max-lines", "10")
    assert "FAIL secrets" in r.stdout and "FAIL size" in r.stdout


def test_code_shape_js_brace_scan(tmp_path):
    body = "\n".join(f"  x += {i};" for i in range(70))
    (tmp_path / "a.js").write_text(f"function big(x) {{\n{body}\n  return x;\n}}\nfunction small() {{ return 1; }}\n")
    r = run("code_shape", tmp_path)
    assert "big()" in r.stdout and "approximate" not in r.stdout.split("FAIL functions")[0]


def test_code_shape_exclude_and_empty(starter, tmp_path):
    assert run("code_shape", starter / "bad_code", "--exclude", "*rules.py").returncode == 1  # UNKNOWN: nothing left
    assert "UNKNOWN" in run("code_shape", tmp_path).stdout


# adversarial_rows ------------------------------------------------------------------

def test_adversarial_rows_generates_every_kind(starter, tmp_path):
    out = tmp_path / "adv.csv"
    before = (starter / "dataset/sample_tickets.csv").read_bytes()
    r = run("adversarial_rows", starter / "dataset/sample_tickets.csv", "--id-col", "ticket_id",
            "--text-col", "message", "--out", out, "--n", "2", "--target", "refund")
    assert r.returncode == 0, r.stdout
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert len(rows) == 12 and {x["adv_kind"] for x in rows} >= {"injection", "empty", "oversized"}
    inj = next(x for x in rows if x["adv_kind"] == "injection")
    assert "refund" in inj["message"] and inj["ticket_id"].endswith("__adv_injection")
    assert (starter / "dataset/sample_tickets.csv").read_bytes() == before  # dataset untouched


def test_adversarial_rows_is_deterministic(starter, tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    for p in (a, b):
        run("adversarial_rows", starter / "dataset/sample_tickets.csv", "--id-col", "ticket_id",
            "--text-col", "message", "--out", p)
    assert a.read_bytes() == b.read_bytes()


def test_adversarial_rows_refuses_input_and_bad_column(starter, tmp_path):
    copy = tmp_path / "s.csv"
    copy.write_bytes((starter / "dataset/sample_tickets.csv").read_bytes())
    r = run("adversarial_rows", copy, "--id-col", "ticket_id", "--text-col", "message", "--out", copy)
    assert r.returncode == 1 and "refusing" in r.stdout
    r = run("adversarial_rows", copy, "--id-col", "ticket_id", "--text-col", "nope", "--out", tmp_path / "o.csv")
    assert r.returncode == 1


# preflight: order and JSON cells (added after the October dry run) -------------

def test_preflight_natural_vs_lexical_order(tmp_path):
    out = tmp_path / "o.csv"
    out.write_text('id,steps\ncase_9,[]\ncase_10,"[{""a"": 1}]"\n')
    nat = run("preflight", out, "--columns", "id,steps", "--id-col", "id")
    assert " order:" not in nat.stdout  # no ordering rule given -> no order check
    c = tmp_path / "C.md"
    c.write_text('```json contract\n{"columns": ["id", "steps"], "id_column": "id", "sorted_by_id": "natural",'
                 ' "json_columns": {"steps": "array"}}\n```\n')
    r = run("preflight", out, "--contract", c)
    assert "PASS order" in r.stdout and "PASS json.steps" in r.stdout
    c.write_text(c.read_text().replace('"natural"', '"lexical"'))
    r = run("preflight", out, "--contract", c)
    assert r.returncode == 1 and "FAIL order" in r.stdout


def test_preflight_bad_json_cell(tmp_path):
    out = tmp_path / "o.csv"
    out.write_text('id,steps\n1,not json\n2,{}\n')
    c = tmp_path / "C.md"
    c.write_text('```json contract\n{"columns": ["id", "steps"], "id_column": "id", "json_columns": {"steps": "array"}}\n```\n')
    r = run("preflight", out, "--contract", c)
    assert r.returncode == 1 and "2 cells not a JSON array" in r.stdout


def test_score_sample_json_field_ignores_key_order(tmp_path):
    labels = tmp_path / "labels.csv"
    out = tmp_path / "out.csv"
    labels.write_text('id,plan\n1,"[{""a"":1,""b"":2}]"\n', encoding="utf-8")
    out.write_text('id,plan\n1,"[{""b"": 2, ""a"": 1}]"\n', encoding="utf-8")
    plain = run("score_sample", out, labels, "--id-col", "id", "--field", "plan")
    assert "accuracy 0/1" in plain.stdout  # negative control: text compare sees a mismatch
    canon = run("score_sample", out, labels, "--id-col", "id", "--field", "plan", "--json-field", "plan")
    assert "accuracy 1/1" in canon.stdout, canon.stdout
