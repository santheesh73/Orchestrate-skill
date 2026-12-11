"""config.py: every run setting in one frozen object, built from CLI flags plus env vars.

main.py builds it once and passes it down the 2-minute path. Defaults live here and nowhere else.
Paths are relative to the repo root or come from flags, never absolute. API keys stay in env vars
(read by the adapter) and are never stored on this object or logged.
"""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    input_csv: Path  # rows to answer (--input)
    output_csv: Path  # contract output file (--out)
    from_cache: bool  # replay cached model responses: 0 API calls (--from-cache)
    provider: str  # LLM_PROVIDER: anthropic | openai | gemini
    model: str  # LLM_MODEL: part of the cache key
    max_tool_calls: int  # BOUND: per-row call cap, see docs/CONSTANTS.md
    max_cost_usd: float  # BOUND: MAX_COST_USD; rows after it get fallback rows
    timeout_seconds: float  # BOUND: per model call
    prompt_version: str  # part of the cache key; bump on every prompt edit
    cache_dir: Path  # git-ignored; read by --from-cache
    runs_dir: Path  # git-ignored; per-row log lines and usage


def load_config(argv: list[str] | None = None) -> Config:
    """Build the Config from flags first, then env vars, then the defaults written here."""
    parser = argparse.ArgumentParser(description="Answer every input row and write the output CSV.")
    parser.add_argument("--input", type=Path, required=True, help="input CSV")
    parser.add_argument("--out", type=Path, default=Path("output.csv"), help="output CSV")
    parser.add_argument("--from-cache", action="store_true", help="replay cached responses")
    args = parser.parse_args(argv)
    return Config(
        input_csv=args.input,
        output_csv=args.out,
        from_cache=args.from_cache,
        provider=os.environ.get("LLM_PROVIDER", "anthropic"),
        model=os.environ.get("LLM_MODEL", "<model id>"),
        max_tool_calls=int(os.environ.get("MAX_TOOL_CALLS", "8")),
        max_cost_usd=float(os.environ.get("MAX_COST_USD", "5.0")),
        timeout_seconds=float(os.environ.get("TIMEOUT_SECONDS", "60")),
        prompt_version="v1",
        cache_dir=Path("cache"),
        runs_dir=Path("runs"),
    )
