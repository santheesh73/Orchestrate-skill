"""agent/adapters.py: one model turn behind a Protocol with two implementations, live and replay."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from agent.schema import Ticket


class ModelAdapter(Protocol):
    def submit(self, ticket: Ticket, prompt: str) -> dict[str, object]:
        """Return the arguments of the model's submit_verdict call for one ticket."""
        ...


def cache_key(ticket: Ticket, prompt: str) -> str:
    """sha256 of the input and the prompt (which carries its version), so a prompt edit misses."""
    return hashlib.sha256(f"{ticket.ticket_id}|{ticket.message}|{prompt}".encode()).hexdigest()


@dataclass(frozen=True)
class LiveAdapter:
    model: str
    timeout_seconds: float

    def submit(self, ticket: Ticket, prompt: str) -> dict[str, object]:
        """Call the provider SDK with forced tool use (left out of this fixture)."""
        raise NotImplementedError(f"row {ticket.ticket_id}: live calls need an API key in the env")


@dataclass(frozen=True)
class ReplayAdapter:
    cache_dir: Path

    def submit(self, ticket: Ticket, prompt: str) -> dict[str, object]:
        """Return the cached submit arguments for this ticket and prompt: 0 API calls."""
        cached = self.cache_dir / f"{cache_key(ticket, prompt)}.json"
        return json.loads(cached.read_text(encoding="utf-8"))
