"""agent/prompt_files.py: load the versioned system prompt; prompts never live in code."""

from __future__ import annotations

from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def load_prompt(version: str) -> str:
    """Read agent/prompts/system_<version>.md; the text is part of the cache key."""
    return (PROMPTS_DIR / f"system_{version}.md").read_text(encoding="utf-8")
