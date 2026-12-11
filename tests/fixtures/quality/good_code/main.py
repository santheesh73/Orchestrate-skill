"""main.py: entry point. config -> tickets -> run_all -> write_output (the 2-minute path)."""

from __future__ import annotations

import sys

from agent.adapters import LiveAdapter, ModelAdapter, ReplayAdapter
from agent.prompt_files import load_prompt
from agent.runner import run_all
from config import Config, load_config
from tickets import load_tickets
from writer.csv_writer import write_output


def pick_adapter(config: Config) -> ModelAdapter:
    """Replay from the cache when asked (0 API calls), otherwise call the live model."""
    if config.from_cache:
        return ReplayAdapter(config.cache_dir)
    return LiveAdapter(config.model, config.timeout_seconds)


def main(argv: list[str] | None = None) -> int:
    """Answer every ticket and write the contract CSV; the printed line is the CLI summary."""
    config = load_config(argv)
    prompt = load_prompt(config.prompt_version)
    rows = run_all(load_tickets(config.input_csv), pick_adapter(config), prompt)
    write_output(rows, config.output_csv)
    print(f"wrote {len(rows)} rows to {config.output_csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
