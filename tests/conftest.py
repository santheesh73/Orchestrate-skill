"""Shared helpers: run each skill script as a subprocess, the way a participant would."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
STARTER = ROOT / "tests" / "fixtures" / "starter_synthetic"
FAKE_KEY = "sk-ant-" + "x" * 24  # assembled at runtime so no secret-looking literal is committed

SCRIPTS = {
    "check_log": SKILLS / "hackerrank-orchestrate-kickoff/scripts/check_log.py",
    "draft_contract": SKILLS / "hackerrank-orchestrate-kickoff/scripts/draft_contract.py",
    "install_enforcement": SKILLS / "hackerrank-orchestrate-kickoff/scripts/install_enforcement.py",
    "profile_data": SKILLS / "hackerrank-orchestrate-kickoff/scripts/profile_data.py",
    "preflight": SKILLS / "hackerrank-orchestrate-test-fix/scripts/preflight.py",
    "score_sample": SKILLS / "hackerrank-orchestrate-test-fix/scripts/score_sample.py",
    "rerun_diff": SKILLS / "hackerrank-orchestrate-test-fix/scripts/rerun_diff.py",
    "noise_floor": SKILLS / "hackerrank-orchestrate-test-fix/scripts/noise_floor.py",
    "coupling_scan": SKILLS / "hackerrank-orchestrate-test-fix/scripts/coupling_scan.py",
    "code_shape": SKILLS / "hackerrank-orchestrate-test-fix/scripts/code_shape.py",
    "code_quality": SKILLS / "hackerrank-orchestrate-test-fix/scripts/code_quality.py",
    "adversarial_rows": SKILLS / "hackerrank-orchestrate-test-fix/scripts/adversarial_rows.py",
    "optlib": SKILLS / "hackerrank-orchestrate-test-fix/scripts/optlib.py",
    "split_samples": SKILLS / "hackerrank-orchestrate-test-fix/scripts/split_samples.py",
    "experiment": SKILLS / "hackerrank-orchestrate-test-fix/scripts/experiment.py",
    "prompt_ab": SKILLS / "hackerrank-orchestrate-test-fix/scripts/prompt_ab.py",
    "history": SKILLS / "hackerrank-orchestrate-test-fix/scripts/history.py",
    "interview_drill": SKILLS / "hackerrank-orchestrate-interview/scripts/interview_drill.py",
    "package_submission": SKILLS / "hackerrank-orchestrate-package/scripts/package_submission.py",
    "package_transcript": SKILLS / "hackerrank-orchestrate-package/scripts/package_transcript.py",
    "check_evaluation": SKILLS / "hackerrank-orchestrate-test-fix/scripts/check_evaluation.py",
    "profile_sqlite": SKILLS / "hackerrank-orchestrate-kickoff/scripts/profile_sqlite.py",
}


def run(name: str, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(SCRIPTS[name]), *map(str, args)],
                          capture_output=True, text=True, cwd=cwd, timeout=120)


@pytest.fixture
def starter() -> Path:
    return STARTER
