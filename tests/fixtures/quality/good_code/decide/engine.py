"""decide/engine.py: the pure rule table; the first matching rule wins (2-minute path step 4)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from agent.schema import Observation, Verdict
from decide.constants import REFUND_LIMIT_CENTS


@dataclass(frozen=True)
class Rule:
    rule_id: str
    reads: frozenset[str]  # the only Observation fields `when` may read; tested for text isolation
    when: Callable[[Observation], bool]
    verdict: Verdict


@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    verdict: Verdict


# Uncertainty and the refund limit come before evidence: the spec sends both to a human (§3).
RULES = (
    Rule("R1_uncertain", frozenset({"is_uncertain"}), lambda obs: obs.is_uncertain, "escalate"),
    Rule(
        "R2_over_limit",
        frozenset({"amount_cents"}),
        lambda obs: obs.amount_cents > REFUND_LIMIT_CENTS,
        "escalate",
    ),
    Rule("R3_no_evidence", frozenset({"evidence_ids"}), lambda obs: not obs.evidence_ids, "deny"),
    Rule("R4_refund", frozenset(), lambda obs: True, "refund"),
)


def decide(observation: Observation) -> RuleResult:
    """Return the first rule whose condition holds; RULES order is the spec's precedence."""
    winner = next(rule for rule in RULES if rule.when(observation))
    return RuleResult(winner.rule_id, winner.verdict)
