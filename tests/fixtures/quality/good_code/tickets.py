"""tickets.py: load the input CSV into typed Ticket rows (input loading, kept apart from logic)."""

from __future__ import annotations

import csv
from pathlib import Path

from agent.schema import Ticket


def load_tickets(path: Path) -> list[Ticket]:
    """Read every input row; a missing column raises KeyError naming it."""
    with path.open(newline="", encoding="utf-8") as handle:
        return [Ticket(row["ticket_id"], row["message"]) for row in csv.DictReader(handle)]
