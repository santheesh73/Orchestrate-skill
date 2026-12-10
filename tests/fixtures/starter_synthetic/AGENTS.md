# AGENTS.md — Refund Desk (fictional starter for tests)

## Logging (mandatory)
Append every turn to `log.txt` in the same directory as this file (the repository root).

Each entry starts with `## [ISO-8601 timestamp] Title`. The first entry of a session is titled `SESSION START`.
Every entry MUST contain exactly one `tool=` line (the exact coding harness name) and exactly one
`model=` line (the exact model identifier). Per-turn entries MUST contain a `User Prompt` block with
the user's message verbatim (secrets redacted).

## Submission
Submit `code.zip`, `output.csv` and `log.txt`. code.zip MUST include `README.md`.
