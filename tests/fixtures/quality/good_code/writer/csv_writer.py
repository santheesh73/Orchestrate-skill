"""writer/csv_writer.py: write_output, the contract columns written atomically (last step)."""

from __future__ import annotations

import csv
import os
from pathlib import Path

from decide.gate import OutputRow

COLUMNS = ("ticket_id", "verdict", "justification")


def write_output(rows: list[OutputRow], path: Path) -> None:
    """Write every row in the contract's column order, then replace the old file in one step."""
    partial = path.with_name(path.name + ".partial")
    with partial.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        writer.writerows((row.ticket_id, row.verdict, row.justification) for row in rows)
    os.replace(partial, path)
