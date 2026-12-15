# Editions and contract drift

Read from the official starters `interviewstreet/hackerrank-orchestrate-{may,june,august,september,october}26` on 2026-12-10 (VERIFIED unless marked). The lesson: **the contract changes every month. Re-read it; never reuse last month's.**

| Edition | Task | Output | Log location | Log fields | New requirement |
|---|---|---|---|---|---|
| May 2026 | Support triage across three help-centre corpora: answer safely from the corpus or escalate | `output.csv` inside `support_tickets/` (INFERRED from the starter tree) | `$HOME/hackerrank_orchestrate/log.txt` | `tool=` | `evalutation_criteria.md` (sic) published in the starter |
| June 2026 | Multimodal damage-claim review (car / laptop / package images + conversation + history): supports / contradicts / not enough info | `output.csv` from `dataset/claims.csv` | `$HOME/hackerrank_orchestrate/log.txt` | `tool=` | an `evaluation/` folder evaluating on `dataset/sample_claims.csv` |
| August 2026 | WhatsApp notification router (text, image posters, voice notes), personalised per user: interrupt now / batch / mute | `output.csv`, exact columns listed | `$HOME/hackerrank_orchestrate_august26/log.txt` (per-edition folder) | `tool=` | multimodal input incl. audio |
| September 2026 | "Buy or Wait": affordability decision (pay in full / partial / instalments / wait / don't) | `output.csv`, exact columns in order | **repo root** `log.txt` beside `AGENTS.md` | strict `tool=` (exact harness, not a model, not generic; re-read the entry after writing) | `evaluation/usage_report.md` (providers, models, calls, tokens, cost) inside code.zip |
| October 2026 | "Ghost Data Still Exists": deletion audit across systems; decide complete or not, ordered remediation or verification steps | `output.csv` at repo root; `sample_output.csv` (32 rows) shows serialization | repo root `log.txt` | `tool=` **and** `model=` (exact model id; `unknown`/family names invalid) | `agent_trace_instructions.md` (full agent trace as `agent-trace.zip`, e.g. Claude Code session JSONL + `/export`); `evaluation/evaluation_report.md` (status, step/field and sequence accuracy, ≥3 own cases, failures fixed) and `evaluation/usage_report.md` again; `steps_json` JSON-in-cell column; rows sorted by `case_id`; exact welcome text and submission URL rules in AGENTS.md |
| December 2026 | "Are the Campaigns Working?": 30 client campaigns; fund ads, split a budget across placements, recommend creative edits and A/B tests from 7 SQLite reports plus images and video, using only evidence published by each request's `as_of` | `output.csv` at repo root, 8 columns (`case_id`, `allocations_json`, `unallocated_budget_usd`, `decision_metrics_json`, `creative_recommendations_json`, `comparisons_json`, `evidence_refs_json`, `rationale`); every `_json` cell a compact single-line array of objects; UTF-8, LF; `null` for pending, `0` for measured zero | repo root `log.txt` beside `AGENTS.md`; per-turn labels User Prompt / Agent Response Summary / Actions / Context | `tool=` and `model=` in every entry | an **evaluator** in `code/` with `evaluation/evaluation.md` (one verdict per scored case), `evaluation/usage_report.md`, scored agent traces in `code.zip`; **three uploads**: `code.zip`, `output.csv`, `chat_transcript.zip` (= `log.txt` + `agent-trace.zip`, no enclosing folder); output must come from running the solution through its API, never hand-edited; AI interview after final submission |

## December drift (VERIFIED from the starter, commit of 2026-12-12)

- **Three uploads, one nested.** `chat_transcript.zip` holds exactly `log.txt` and `agent-trace.zip` at its root. `package_transcript.py` builds and checks it; session files come from `agent_trace_instructions.md` (Claude Code: `~/.claude/projects/`, copied after the session is closed; hosted or cloud sessions need their own export, and any gap is recorded in `log.txt`).
- **The evaluator is a deliverable.** Run it on the agent for the provided requests; one verdict per scored `case_id`, each with a reason and relevant steps, in `evaluation/evaluation.md`. `check_evaluation.py` checks completeness; `references/evaluator.md` (test-fix) says what the three review stages check.
- **Time travel is the trap.** Base each plan on evidence available by `as_of`: reports have publication dates, and a pending result must not change today's allocation. Filter in the tool, in code, never in the prompt.
- **Arithmetic is code.** `unallocated_budget_usd` comes from the rollout allocations alone (test costs excluded); spend limits, eligibility and the secondary-metric limit are gate checks.
- **Non-CSV inputs.** Seven SQLite files and `media/` images and video (`profile_sqlite.py` at kickoff). Video claims need timestamps measured from the start of the original video.
- **Serialization.** Compact single-line JSON, LF line endings, UTF-8; `preflight.py` checks both when the contract sets `json_compact` and `line_endings`.
- **Run it for real.** `output.csv` is generated by running the solution; fix the solution or writer and rerun, never patch rows.

## Earlier drift (still useful)

- Log path moved twice and fields grew once. Pass both to `check_log.py` explicitly.
- Required extra files appeared (`evaluation/`, `usage_report.md`, trace ZIP). Grep the starter for "must", "required", "include".
- Sample labels moved from implicit to an explicit `sample_output.csv`. Use it for `score_sample.py`.
- Serialization rules (list separators, ordering, casing) became stricter. Copy them verbatim into `CONTRACT.md`.

## Updating this file after an edition

1. Clone the new starter into a scratch folder outside the challenge repo.
2. Add a row above: task, output, log location, log fields, new requirement. Mark VERIFIED only for what the starter states.
3. If the log format changed shape (not just fields), add a fixture log to `tests/fixtures/` and a test for `check_log.py`.
4. Record the change in `CHANGELOG.md`.
