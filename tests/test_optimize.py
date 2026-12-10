"""Optimization loop: split, experiment, prompt_ab, history. Each verdict has a planted case."""

import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import pytest
from conftest import ROOT, SKILLS, STARTER, run

AGENT = ROOT / "tests" / "fixtures" / "fake_agent.py"
LABELS = "dataset/sample_output.csv"
CMD = f'"{sys.executable}" "{AGENT}" --input dataset/sample_tickets.csv --labels {LABELS} --out {{out}}'
FAKE_VARS = ("FAKE_WRONG", "FAKE_FLIP", "FAKE_SEED", "FAKE_CRASH", "FAKE_BREAK", "FAKE_COST")


@pytest.fixture
def proj(tmp_path, monkeypatch):
    p = tmp_path / "repo"
    shutil.copytree(STARTER, p)
    for var in FAKE_VARS:
        monkeypatch.delenv(var, raising=False)
    r = run("split_samples", "dataset/sample_tickets.csv", LABELS, "--id-col", "ticket_id", cwd=p)
    assert r.returncode == 0, r.stdout
    return p


def split(p):
    return json.loads((p / "runs/split.json").read_text())


def agent(p, out, **env):
    e = {k: v for k, v in os.environ.items() if k not in FAKE_VARS} | env
    subprocess.run(CMD.replace("{out}", str(out)), shell=True, cwd=p, env=e, check=True, capture_output=True)


def noise(p, flipping=(), mode="live"):
    (p / "runs/noise.json").write_text(json.dumps({"fields": {"decision": {"flips": len(flipping),
                                                   "flipping_ids": list(flipping)}}, "mode": mode}))


def experiment(p, eid, monkeypatch, *extra, **env):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    r = run("experiment", "--id", eid, "--hypothesis", f"hypothesis {eid}", "--change", "code/agent.py::run - test",
            "--class", "A", "--baseline", "runs/baseline.csv", "--run-cmd", CMD, "--labels", LABELS,
            "--id-col", "ticket_id", "--field", "decision", "--split", "runs/split.json",
            "--noise-floor", "runs/noise.json", *extra, cwd=p)
    for k in env:
        monkeypatch.delenv(k)
    return r


# split -------------------------------------------------------------------------------------------

def test_split_is_deterministic_and_refuses_overwrite(proj):
    first = split(proj)
    again = run("split_samples", "dataset/sample_tickets.csv", LABELS, "--id-col", "ticket_id",
                "--out", "runs/split2.json", cwd=proj)
    assert again.returncode == 0
    second = json.loads((proj / "runs/split2.json").read_text())
    assert (first["tune"], first["check"], first["hash"]) == (second["tune"], second["check"], second["hash"])
    assert sorted(first["tune"] + first["check"]) == ["T001", "T002", "T003", "T004", "T005", "T006"]
    refused = run("split_samples", "dataset/sample_tickets.csv", LABELS, "--id-col", "ticket_id", cwd=proj)
    assert refused.returncode == 2 and "invalidates every comparison" in refused.stdout


def test_split_stratify_keeps_rare_labels_in_tune(proj):
    r = run("split_samples", "dataset/sample_tickets.csv", LABELS, "--id-col", "ticket_id", "--stratify", "decision",
            "--out", "runs/strat.json", cwd=proj)
    s = json.loads((proj / "runs/strat.json").read_text())
    assert "label 'deny' has 1 rows" in r.stdout and "label 'escalate' has 2 rows" in r.stdout
    assert len(s["check"]) == 1 and s["check"][0] in {"T001", "T003", "T006"}  # one of the three refunds


def test_hash_mismatch_is_detected(proj, monkeypatch):
    agent(proj, proj / "runs/baseline.csv")
    noise(proj)
    labels = proj / LABELS
    labels.write_text(labels.read_text().replace("T006,refund", "T006,deny"))
    scored = run("score_sample", "runs/baseline.csv", LABELS, "--id-col", "ticket_id", "--field", "decision",
                 "--split", "runs/split.json", "--part", "tune", cwd=proj)
    assert scored.returncode == 1 and "hash mismatch" in scored.stdout
    r = experiment(proj, "E1", monkeypatch)
    assert r.returncode == 2 and "hash mismatch" in r.stdout


def test_score_sample_and_rerun_diff_per_part(proj):
    s = split(proj)
    agent(proj, proj / "runs/a.csv", FAKE_WRONG=s["check"][0])
    tune = run("score_sample", "runs/a.csv", LABELS, "--id-col", "ticket_id", "--field", "decision",
               "--split", "runs/split.json", "--part", "tune", cwd=proj)
    check = run("score_sample", "runs/a.csv", LABELS, "--id-col", "ticket_id", "--field", "decision",
                "--split", "runs/split.json", "--part", "check", cwd=proj)
    assert f"accuracy {len(s['tune'])}/{len(s['tune'])}" in tune.stdout
    assert f"accuracy {len(s['check']) - 1}/{len(s['check'])}" in check.stdout
    agent(proj, proj / "runs/b.csv")
    d = run("rerun_diff", "runs/a.csv", "runs/b.csv", "--id-col", "ticket_id", "--labels", LABELS, "--field", "decision",
            "--split", "runs/split.json", "--part", "tune", cwd=proj)
    assert "labels.FIXED: 0" in d.stdout and "part tune" in d.stdout


# experiment --------------------------------------------------------------------------------------

def test_real_improvement_keeps_and_records(proj, monkeypatch):
    s = split(proj)
    agent(proj, proj / "runs/baseline.csv", FAKE_WRONG=",".join(s["tune"][:2]))
    noise(proj)
    before = hashlib.sha256((proj / "runs/baseline.csv").read_bytes()).hexdigest()
    r = experiment(proj, "E1", monkeypatch, "--ceiling-rows", ",".join(s["tune"][:2]), FAKE_COST="0.05")
    assert r.returncode == 0 and r.stdout.strip().endswith("VERDICT: KEEP"), r.stdout
    record = (proj / "docs/experiments.md").read_text()
    labels = re.findall(r"^([A-Z ]+):", record.split("### E1", 1)[1], re.M)
    assert labels == ["CHANGE", "CLAIM", "METRIC", "BASELINE", "CEILING", "RESULT", "BLAST RADIUS", "COUNTERFACTUAL", "VERDICT"]
    assert "CEILING:        2 rows" in record and "COUNTERFACTUAL: TODO" in record
    row = list(csv.DictReader((proj / "runs/history.csv").open()))[0]
    assert (row["id"], row["verdict"], row["tune_gain"], row["cost_usd"]) == ("E1", "KEEP", "2", "0.05")
    assert hashlib.sha256((proj / "runs/baseline.csv").read_bytes()).hexdigest() == before
    assert run("experiment", "--help").returncode == 0
    again = experiment(proj, "E1", monkeypatch)
    assert again.returncode == 2 and "use a new experiment id" in again.stdout


def test_gain_below_noise_floor_reverts(proj, monkeypatch):
    s = split(proj)
    agent(proj, proj / "runs/baseline.csv", FAKE_WRONG=s["tune"][0])
    noise(proj, flipping=s["tune"][:2])
    r = experiment(proj, "E2", monkeypatch)
    assert r.returncode == 3 and "gain not above the noise floor" in r.stdout


def test_tune_gain_with_check_drop_is_overfitting(proj, monkeypatch):
    s = split(proj)
    agent(proj, proj / "runs/baseline.csv", FAKE_WRONG=",".join(s["tune"][:2]))
    noise(proj)
    r = experiment(proj, "E3", monkeypatch, FAKE_WRONG=s["check"][0])
    assert r.returncode == 3 and "overfitting" in r.stdout


def test_unexplained_broke_reverts_and_explained_keeps(proj, monkeypatch):
    s = split(proj)
    a, b, c = s["tune"][:3]
    agent(proj, proj / "runs/baseline.csv", FAKE_WRONG=f"{a},{b}")
    noise(proj)
    r = experiment(proj, "E4", monkeypatch, FAKE_WRONG=c)
    assert r.returncode == 3 and "BROKE 1 unexplained" in r.stdout
    ok = experiment(proj, "E5", monkeypatch, "--explain-broke", c, FAKE_WRONG=c)
    assert ok.returncode == 0, ok.stdout


def test_crash_is_fail_and_recorded(proj, monkeypatch):
    agent(proj, proj / "runs/baseline.csv")
    noise(proj)
    r = experiment(proj, "E6", monkeypatch, FAKE_CRASH="1")
    assert r.returncode == 1 and "VERDICT: FAIL" in r.stdout and "KeyError" in r.stdout
    assert "VERDICT:        FAIL" in (proj / "docs/experiments.md").read_text()
    assert list(csv.DictReader((proj / "runs/history.csv").open()))[0]["verdict"] == "FAIL"


def test_contract_break_reverts(proj, monkeypatch):
    s = split(proj)
    agent(proj, proj / "runs/baseline.csv", FAKE_WRONG=s["tune"][0])
    noise(proj)
    r = experiment(proj, "E7", monkeypatch, FAKE_BREAK="1")
    assert r.returncode == 3 and "contract FAIL in preflight" in r.stdout


def git(p, *args):
    env = os.environ | {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    return subprocess.run(["git", *args], cwd=p, env=env, capture_output=True, text=True, check=True)


def test_git_refuses_dirty_tree_and_commits_on_keep(proj, monkeypatch):
    s = split(proj)
    agent(proj, proj / "runs/baseline.csv", FAKE_WRONG=s["tune"][0])
    noise(proj)
    (proj / "code").mkdir(exist_ok=True)
    (proj / "code/agent.py").write_text("x = 1\n")
    git(proj, "init", "-q")
    git(proj, "add", "-A")
    git(proj, "commit", "-qm", "base")
    (proj / "notes.txt").write_text("unrelated change\n")
    dirty = experiment(proj, "E8", monkeypatch, "--git")
    assert dirty.returncode == 2 and "outside --change" in dirty.stdout and "notes.txt" in dirty.stdout
    (proj / "notes.txt").unlink()
    (proj / "code/agent.py").write_text("x = 2\n")
    for k, v in {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                 "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}.items():
        monkeypatch.setenv(k, v)
    kept = experiment(proj, "E9", monkeypatch, "--git")
    assert kept.returncode == 0 and "GIT: committed E9" in kept.stdout, kept.stdout
    assert "E9: hypothesis E9 [KEEP]" in git(proj, "log", "--oneline", "-1").stdout
    (proj / "code/agent.py").write_text("x = 3\n")
    reverted = experiment(proj, "E10", monkeypatch, "--git", FAKE_WRONG=s["check"][0])
    assert reverted.returncode == 3 and "git restore -- code/agent.py" in reverted.stdout
    assert (proj / "code/agent.py").read_text() == "x = 3\n"  # never restored by the script


# prompt_ab ---------------------------------------------------------------------------------------

def ab(p, monkeypatch, env_a, env_b, *extra):
    def cmd(env):
        prefix = " ".join(f"{k}={v}" for k, v in env.items())
        return f"env {prefix} {CMD}" if prefix else CMD
    return run("prompt_ab", "--a-name", "v1", "--b-name", "v2", "--run-cmd-a", cmd(env_a), "--run-cmd-b", cmd(env_b),
               "--labels", LABELS, "--id-col", "ticket_id", "--field", "decision", "--split", "runs/split.json",
               "--noise-floor", "runs/noise.json", *extra, cwd=p)


posix_only = pytest.mark.skipif(os.name == "nt", reason="uses the POSIX env command to set variables per variant")


@posix_only
def test_ab_better_variant_wins(proj, monkeypatch):
    s = split(proj)
    noise(proj)
    r = ab(proj, monkeypatch, {"FAKE_WRONG": ",".join(s["tune"][:2])}, {}, "--yes")
    assert r.returncode == 0 and "VERDICT: ADOPT v2" in r.stdout, r.stdout
    data = json.loads((proj / "runs/ab_v1_vs_v2.json").read_text())
    assert data["verdict"] == "KEEP" and data["paired"] == {"b_wins": 2, "b_losses": 0}


@posix_only
def test_ab_equal_variants_give_no_evidence(proj, monkeypatch):
    noise(proj)
    r = ab(proj, monkeypatch, {}, {}, "--yes")
    assert "VERDICT: NO EVIDENCE" in r.stdout and "keep the cheaper/simpler variant, v1" in r.stdout


@posix_only
def test_ab_flags_unstable_variant(proj, monkeypatch):
    s = split(proj)
    noise(proj)
    r = ab(proj, monkeypatch, {}, {"FAKE_FLIP": ",".join(s["tune"][:2]), "FAKE_SEED": "auto"}, "--yes")
    assert "UNSTABLE" in r.stdout.split("PASS v2:", 1)[1].splitlines()[0]


@posix_only
def test_ab_budget_guards(proj, monkeypatch):
    noise(proj)
    over = ab(proj, monkeypatch, {}, {}, "--est-cost-per-row", "1", "--max-cost", "0.5", "--yes")
    assert over.returncode == 2 and "over --max-cost" in over.stdout and not (proj / "runs/ab_v1_r1.csv").exists()
    unconfirmed = ab(proj, monkeypatch, {}, {})
    assert unconfirmed.returncode == 3 and "--yes" in unconfirmed.stdout
    stopped = ab(proj, monkeypatch, {"FAKE_COST": "1"}, {"FAKE_COST": "1"}, "--max-cost", "1.5", "--yes")
    assert stopped.returncode == 2 and "STOPPED: budget" in stopped.stdout
    assert not (proj / "runs/ab_v1_r2.csv").exists()


# history -----------------------------------------------------------------------------------------

def test_history_summary_matches_csv(proj, monkeypatch):
    s = split(proj)
    agent(proj, proj / "runs/baseline.csv", FAKE_WRONG=",".join(s["tune"][:2]))
    noise(proj)
    experiment(proj, "E1", monkeypatch)                                  # KEEP: 4 -> 6
    experiment(proj, "E2", monkeypatch, FAKE_WRONG=s["check"][0])        # REVERT: check drop
    r = run("history", "runs/history.csv", "--markdown", cwd=proj)
    assert r.returncode == 0
    assert "2 changes tried, 1 kept, 1 reverted; decision 4->6/6 on the labelled sample" in r.stdout
    assert "PASS rejected: E2" in r.stdout and "overfitting" in r.stdout
    spark = next(ln for ln in r.stdout.splitlines() if "sparkline" in ln)
    spark.encode("cp1252")  # a Windows console must be able to print the summary
    md = (proj / "evaluation/iteration-summary.md").read_text(encoding="utf-8")
    assert "MEASURED" in md and "| E1 |" in md and "| E2 |" in md
    empty = proj / "runs/empty.csv"
    empty.write_text("")
    assert run("history", empty, cwd=proj).returncode == 1


# docs ---------------------------------------------------------------------------------------------

def test_every_lever_names_an_existing_measurement_script():
    text = (SKILLS / "hackerrank-orchestrate-test-fix/references/optimization-levers.md").read_text()
    scripts = {p.name for p in SKILLS.glob("*/scripts/*.py")}
    body = text.split("## Hypothesis queue", 1)[0]
    rows = [ln for ln in body.splitlines() if ln.startswith("| ") and not ln.startswith(("| Lever", "|---"))]
    assert len(rows) >= 20
    for row in rows:
        named = set(re.findall(r"\b([a-z_]+\.py)\b", row))
        assert named and named <= scripts, row
