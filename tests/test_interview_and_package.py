"""interview_drill.py questions are grounded; package_submission.py clean-room and scans."""

import json
import shutil

from conftest import FAKE_KEY, run


def test_interview_drill_grounded(starter, tmp_path):
    consts = tmp_path / "CONSTANTS.md"
    consts.write_text("| `MAX_TOOL_CALLS` | 6 | BOUND |\n")
    wrong = tmp_path / "wrong.csv"
    wrong.write_text("id,field,gold,predicted\nT003,decision,refund,deny\n")
    out = tmp_path / "drill.md"
    r = run("interview_drill", starter / "code", "--constants", consts, "--worst", wrong, "--out", out)
    assert r.returncode == 0, r.stderr
    text = out.read_text()
    assert "AUTO_REFUND_LIMIT" in text.split("## Named constants")[0]  # missing from CONSTANTS.md
    assert "loop.py" in text and "T003" in text and "Where exactly is the model called" in text


def test_interview_drill_negative_controls(starter, tmp_path):
    assert run("interview_drill", tmp_path / "missing").returncode == 2
    bad = tmp_path / "w.csv"
    bad.write_bytes(b"\xff\xfe\x00")
    assert run("interview_drill", starter / "code", "--worst", bad).returncode == 2
    (tmp_path / "empty").mkdir()
    assert run("interview_drill", tmp_path / "empty").returncode == 3


def make_project(tmp_path, starter):
    p = tmp_path / "proj"
    (p / "dataset").mkdir(parents=True)
    shutil.copy(starter / "dataset/sample_tickets.csv", p / "dataset/sample_tickets.csv")
    (p / "main.py").write_text(
        "import csv\n"
        "rows = list(csv.DictReader(open('dataset/sample_tickets.csv', encoding='utf-8')))\n"
        "with open('output.csv', 'w', newline='', encoding='utf-8') as fh:\n"
        "    w = csv.writer(fh)\n"
        "    w.writerow(['ticket_id', 'decision', 'evidence_ids', 'justification'])\n"
        "    for r in rows:\n"
        "        w.writerow([r['ticket_id'], 'escalate', '', 'Escalate: replay of cached evidence ' + r['ticket_id']])\n")
    (p / "README.md").write_text("# demo\n`python main.py`\n")
    contract = {"input": "dataset/sample_tickets.csv", "output": "output.csv", "id_column": "ticket_id",
                "columns": ["ticket_id", "decision", "evidence_ids", "justification"],
                "enums": {"decision": ["refund", "deny", "escalate"]}, "allow_blank": ["evidence_ids"],
                "require_order": False, "code_files": ["main.py", "README.md"], "required_code_files": ["README.md"],
                "artifacts": {"output.csv": "output.csv"}}
    (p / "contract.json").write_text(json.dumps(contract))
    import subprocess
    import sys
    subprocess.run([sys.executable, "main.py"], cwd=p, check=True)
    return p


def test_package_clean_room_pass(starter, tmp_path):
    p = make_project(tmp_path, starter)
    r = run("package_submission", "--repo", p, "--contract", p / "contract.json", "--out", "sub",
            "--clean-room", "python main.py", "--clean-room-data", "dataset")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "PASS clean-room" in r.stdout and "PACKAGE BUILT" in r.stdout and "PASS scans" in r.stdout
    assert (p / "sub/code.zip").is_file() and (p / "sub/manifest.json").is_file()


def test_package_clean_room_mismatch_publishes_nothing(starter, tmp_path):
    p = make_project(tmp_path, starter)
    (p / "main.py").write_text((p / "main.py").read_text().replace("'escalate'", "'deny'"))
    r = run("package_submission", "--repo", p, "--contract", p / "contract.json", "--out", "sub",
            "--clean-room", "python main.py", "--clean-room-data", "dataset")
    assert r.returncode == 1 and "differs" in r.stderr
    assert not (p / "sub").exists()


def test_package_without_clean_room_is_unknown(starter, tmp_path):
    p = make_project(tmp_path, starter)
    r = run("package_submission", "--repo", p, "--contract", p / "contract.json", "--out", "sub")
    assert r.returncode == 0 and "UNKNOWN clean-room" in r.stdout


def test_package_scans_secret_and_abs_path(starter, tmp_path):
    p = make_project(tmp_path, starter)
    main = (p / "main.py").read_text()
    (p / "main.py").write_text(main + f"KEY = '{FAKE_KEY}'\n")
    r = run("package_submission", "--repo", p, "--contract", p / "contract.json", "--out", "s1", "--check-only")
    assert r.returncode == 1 and "secret" in r.stderr
    (p / "main.py").write_text(main + "PATH = '/home/alice/data.csv'\n")
    r = run("package_submission", "--repo", p, "--contract", p / "contract.json", "--out", "s2", "--check-only")
    assert r.returncode == 1 and "absolute path" in r.stderr


def test_package_clean_room_rejects_check_only(starter, tmp_path):
    p = make_project(tmp_path, starter)
    r = run("package_submission", "--repo", p, "--contract", p / "contract.json", "--out", "s",
            "--check-only", "--clean-room", "python main.py")
    assert r.returncode == 2


def test_package_allows_empty_init_but_not_empty_source(starter, tmp_path):
    repo = make_project(tmp_path, starter)
    contract = repo / "contract.json"
    (repo / "pkg").mkdir()
    (repo / "pkg/__init__.py").write_text("", encoding="utf-8")
    data = json.loads(contract.read_text(encoding="utf-8"))
    data["code_files"].append("pkg/__init__.py")
    contract.write_text(json.dumps(data), encoding="utf-8")
    ok = run("package_submission", "--repo", repo, "--contract", contract, "--out", "b1", "--check-only")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    (repo / "pkg/empty.py").write_text("", encoding="utf-8")
    data["code_files"].append("pkg/empty.py")
    contract.write_text(json.dumps(data), encoding="utf-8")
    bad = run("package_submission", "--repo", repo, "--contract", contract, "--out", "b2", "--check-only")
    assert bad.returncode != 0 and "empty" in (bad.stdout + bad.stderr)
