"""decide/gate.py: compare the model's verdict with the engine's; code wins when they disagree."""

from __future__ import annotations

from dataclasses import dataclass

from agent.schema import Observation, Verdict
from decide.engine import RuleResult


@dataclass(frozen=True)
class OutputRow:
    ticket_id: str
    verdict: Verdict
    gate_action: str  # agree | repaired:<rule> | fallback:<reason>
    justification: str


def check(observation: Observation, result: RuleResult) -> OutputRow:
    """Ship the engine's verdict and record agree or repaired:<rule>, so each row is auditable."""
    agrees = observation.verdict_observed == result.verdict
    action = "agree" if agrees else f"repaired:{result.rule_id}"
    evidence = ", ".join(observation.evidence_ids) or "none"
    return OutputRow(
        observation.ticket_id, result.verdict, action, f"rule {result.rule_id}; evidence {evidence}"
    )


def fallback_row(ticket_id: str, reason: str) -> OutputRow:
    """The honest row for a failure: escalate, and say what failed."""
    return OutputRow(ticket_id, "escalate", f"fallback:{reason}", f"not answered ({reason})")
