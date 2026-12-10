"""tools/evidence_search.py: search_evidence, a read-only tool that returns evidence with ids."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    excerpt: str


def search_evidence(records: tuple[Evidence, ...], identifier: str) -> list[Evidence]:
    """Records whose excerpt mentions identifier, sorted by id; [] when nothing matches."""
    hits = [record for record in records if identifier in record.excerpt]
    return sorted(hits, key=lambda record: record.evidence_id)
