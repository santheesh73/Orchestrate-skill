"""agent/runner_allows.py: allow comments, valid and invalid (fixture)."""
# quality: allow-file magic_numbers — fixture: these thresholds are the spec's own numbers (SPEC)

import logging

logger = logging.getLogger(__name__)


def report(row_id: str) -> None:
    """A valid allow on the same line."""
    print("row", row_id)  # quality: allow print_calls — CLI progress line the README documents


def summarize(row_id: str) -> None:
    """A valid allow on the comment line above."""
    # quality: allow print_calls — one summary line per run, documented in the README
    print("done", row_id)


def call_model(row_id: str) -> str:
    """An allow without a reason: rejected, so the finding stays."""
    try:
        return row_id.upper()
    except Exception:  # quality: allow broad_except
        logger.warning("failed row_id=%s", row_id)
        return ""


def is_large(amount: int) -> bool:
    """An allow naming a check that does not exist: rejected."""
    return amount > 300  # quality: allow magic_number — typo in the check name


def tidy(row_id: str) -> str:
    """An allow that suppresses nothing."""
    return row_id.strip()  # quality: allow print_calls — nothing to allow on this line

# quality: allow-file docstrings — rejected: allow-file must sit in the module header
