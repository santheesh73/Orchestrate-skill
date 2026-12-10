"""agent/runner.py: run_all and run_row, the per-row boundary: a bad row becomes a fallback row."""

from __future__ import annotations

import logging

from agent.adapters import ModelAdapter
from agent.loop import run_agent
from agent.schema import Ticket
from decide.engine import decide
from decide.gate import OutputRow, check, fallback_row

logger = logging.getLogger(__name__)


def run_row(ticket: Ticket, adapter: ModelAdapter, prompt: str) -> OutputRow:
    """Answer one ticket. The only broad except in the code: one bad row never stops the run."""
    try:
        observation = run_agent(ticket, adapter, prompt)
        return check(observation, decide(observation))
    except Exception:
        logger.exception("row_failed row_id=%s", ticket.ticket_id)
        return fallback_row(ticket.ticket_id, reason="agent_error")


def run_all(tickets: list[Ticket], adapter: ModelAdapter, prompt: str) -> list[OutputRow]:
    """Answer every ticket in input order, one output row each."""
    return [run_row(ticket, adapter, prompt) for ticket in tickets]
