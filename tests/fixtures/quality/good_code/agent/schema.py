"""agent/schema.py: the submit_verdict payload, parsed once at the model boundary."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Verdict = Literal["refund", "deny", "escalate"]
VERDICTS: tuple[Verdict, ...] = ("refund", "deny", "escalate")


class SchemaError(ValueError):
    """A submit payload that breaks the schema; the message names the row and the field."""


@dataclass(frozen=True)
class Ticket:
    ticket_id: str
    message: str


@dataclass(frozen=True)
class Observation:
    ticket_id: str
    verdict_observed: Verdict
    evidence_ids: tuple[str, ...]
    amount_cents: int
    is_uncertain: bool


def parse_submit(ticket_id: str, payload: dict[str, object]) -> Observation:
    """Turn the model's submit_verdict arguments into an Observation, or raise SchemaError."""
    verdict = payload.get("verdict")
    if verdict not in VERDICTS:
        raise SchemaError(f"row {ticket_id}: verdict {verdict!r} is not one of {VERDICTS}")
    evidence = payload.get("evidence_ids", [])
    amount = payload.get("amount_cents", 0)
    if not isinstance(evidence, list) or not isinstance(amount, int):
        raise SchemaError(f"row {ticket_id}: evidence_ids must be a list and amount_cents an int")
    ids = tuple(str(item) for item in evidence)
    return Observation(ticket_id, verdict, ids, amount, bool(payload.get("uncertain")))
