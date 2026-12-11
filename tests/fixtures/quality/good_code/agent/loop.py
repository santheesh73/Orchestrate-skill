"""agent/loop.py: run_agent, one model turn ending in submit_verdict (2-minute path step 3)."""

from __future__ import annotations

from agent.adapters import ModelAdapter
from agent.schema import Observation, Ticket, parse_submit


def run_agent(ticket: Ticket, adapter: ModelAdapter, prompt: str) -> Observation:
    """Ask the model for its submit_verdict and parse it once, here, into an Observation."""
    payload = adapter.submit(ticket, prompt)
    return parse_submit(ticket.ticket_id, payload)
