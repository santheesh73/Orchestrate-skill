# Editions and contract drift

Read from the official starters `interviewstreet/hackerrank-orchestrate-{may,june,august,september,october}26` on 2026-12-10 (VERIFIED unless marked). The lesson: **the contract changes every month. Re-read it; never reuse last month's.**

| Edition | Task | Output | Log location | Log fields | New requirement |
|---|---|---|---|---|---|
| May 2026 | Support triage across three help-centre corpora: answer safely from the corpus or escalate | `output.csv` inside `support_tickets/` (INFERRED from the starter tree) | `$HOME/hackerrank_orchestrate/log.txt` | `tool=` | `evalutation_criteria.md` (sic) published in the starter |
| June 2026 | Multimodal damage-claim review (car / laptop / package images + conversation + history): supports / contradicts / not enough info | `output.csv` from `dataset/claims.csv` | `$HOME/hackerrank_orchestrate/log.txt` | `tool=` | an `evaluation/` folder evaluating on `dataset/sample_claims.csv` |
| August 2026 | WhatsApp notification router (text, image posters, voice notes), personalised per user: interrupt now / batch / mute | `output.csv`, exact columns listed | `$HOME/hackerrank_orchestrate_august26/log.txt` (per-edition folder) | `tool=` | multimodal input incl. audio |
| September 2026 | "Buy or Wait": affordability decision (pay in full / partial / instalments / wait / don't) | `output.csv`, exact columns in order | **repo root** `log.txt` beside `AGENTS.md` | strict `tool=` (exact harness, not a model, not generic; re-read the entry after writing) | `evaluation/usage_report.md` (providers, models, calls, tokens, cost) inside code.zip |
| October 2026 | "Ghost Data Still Exists": deletion audit across systems; decide complete or not, ordered remediation or verification steps | `output.csv` at repo root; `sample_output.csv` (32 rows) shows serialization | repo root `log.txt` | `tool=` **and** `model=` (exact model id; `unknown`/family names invalid) | `agent_trace_instructions.md` (full agent trace as `agent-trace.zip`, e.g. Claude Code session JSONL + `/export`); `evaluation/evaluation_report.md` (status, step/field and sequence accuracy, ≥3 own cases, failures fixed) and `evaluation/usage_report.md` again; `steps_json` JSON-in-cell column; rows sorted by `case_id`; exact welcome text and submission URL rules in AGENTS.md |

## Drift to expect in December

- Log path moved twice and fields grew once. Pass both to `check_log.py` explicitly.
- Required extra files appeared (`evaluation/`, `usage_report.md`, trace ZIP). Grep the starter for "must", "required", "include".
- Sample labels moved from implicit to an explicit `sample_output.csv`. Use it for `score_sample.py`.
- Serialization rules (list separators, ordering, casing) became stricter. Copy them verbatim into `CONTRACT.md`.

## Updating this file after an edition

1. Clone the new starter into a scratch folder outside the challenge repo.
2. Add a row above: task, output, log location, log fields, new requirement. Mark VERIFIED only for what the starter states.
3. If the log format changed shape (not just fields), add a fixture log to `tests/fixtures/` and a test for `check_log.py`.
4. Record the change in `CHANGELOG.md`.
