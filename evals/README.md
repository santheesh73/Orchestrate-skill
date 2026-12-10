# Evals

- `triggers.json`: 17 prompts that should load the master skill (5 of them short and informal) and 5 that should not. Protocol: `run_triggers.md`. Run them by hand in Claude Code (fresh session, skills installed) and record whether `hackerrank-orchestrate` was loaded. No live model runs happen in CI; `tests/test_evals.py` only checks the files are well-formed.
- `behavior.json`: 3 scenarios with the expected first actions and things the agent must not do. Set up the fixture, send the prompt, and compare the transcript to the lists.

Record results (date, model, pass/fail per case) in this file when you run them. No results are recorded yet.
