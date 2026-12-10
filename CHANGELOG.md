# Changelog

## 5.1.0 — 2026-12-11

Turns hard rules into checks that run on their own, and saves time during the event. Nothing that worked in 5.0.0 was restructured.

### Added
- **Enforcement kit** (`kickoff/assets/claude/`, installed by `kickoff/scripts/install_enforcement.py`). Why: rules that live only in prose get forgotten at hour 20, and `log.txt` validity and output accuracy were where past runs lost points.
  - `settings.json` deny rules: no edits to `AGENTS.md`; no reading or editing `.env` / `.env.*` (a `!` rule keeps `.env.example`); no `rm -r`/`rm -rf` on `banked/`.
  - `hooks/hook_gate.py` (Stop): runs `check_log.py`, and `preflight.py` once `output.csv` exists, and blocks stopping on any FAIL with the first 3 FAIL lines and a reproduce command. Exits at once when `stop_hook_active` is true; never blocks before a contract exists or when the scripts can't be found; `docs/.gate-off` is the emergency off switch.
  - `hooks/hook_code_shape.py` (PostToolUse on Edit/Write): reports code-shape FAILs for the edited shipped file back to Claude as context. Never blocks.
  - The installer merges into an existing `.claude/settings.json` (deny rules and hooks combined, other keys kept), prints the diff, keeps a `.bak`, and never overwrites a differing hook or agent file.
- **Three read-only subagents** (`kickoff/assets/claude/agents/`): `adversary` (test-fix attack step), `simplifier` (before freeze and on code-shape failures), `judge` (mock interview that cannot read your notes, verdicts verified/unsupported/wrong with file:line, no numeric score). Why: a second reviewer that cannot edit gives findings you decide on, which also shows ownership in the transcript.
- **Prompt pack** (`hackerrank-orchestrate/references/prompts.md`): 10 prompts in the participant's voice with placeholders, a verification step, one constraint, and a follow-up for when it goes wrong. Linked from each phase step. Why: the transcript records prompts word for word.
- **`kickoff/scripts/draft_contract.py`**: writes `docs/CONTRACT.draft.md` from the sample output CSV with every field INFERRED and log fields as TODO. Never writes `CONTRACT.md`; refuses to replace a draft without `--force`. A separate script rather than more `profile_data.py` flags, because it writes a file and profiling only reads. Why: a hand-typed contract with a wrong column order surfaces only at packaging.
- **`evals/run_triggers.md`**: a 10-minute manual protocol for checking that the skill actually loads, recorded in `evals/results-YYYY-MM-DD.md`.
- **Tests**: `test_hooks.py` (stop loop guard, empty repo, pass, invalid log, bad CSV, log-only phase, gate-off, missing scripts, skill dir from contract, code-shape hook, settings template, installer fresh/merge/conflict/bad JSON), `test_agents_prompts.py`, `test_draft_contract.py` (preflight accepts the draft; column-order mismatch fails), a validator agent-check test.

### Changed
- Master skill `description`: added short informal phrasings ("hackerrank challenge mail came", "orchestrate starter cloned", "submission due soon", "AI judge call soon"). Why: real first messages are short, and none of the old trigger words appeared in them. Still under 1024 characters. `triggers.json` has 5 matching informal prompts.
- Master ownership protocol: when a hook blocks, fix the cause; never remove a hook or create `docs/.gate-off` silently.
- Kickoff: new step 2b (install the kit, participant decides) and the contract-draft step; exit gate records the kit decision.
- `tools/validate_skills.py`: checks agent files (frontmatter, explicit `tools`, no write-capable tool, description ≤ 1024 characters) and includes hook scripts in the stdlib-only check.
- README: the new pieces, the new scripts, and a "Before the event" checklist.

### Not done
- **Phase 5, "Reported by participants" judge questions: skipped.** The candidate write-ups (dev.to, Medium, the HackerRank blog and help center) could not be fetched from this environment (blocked hosts). The one readable source, the May 2026 starter's `evalutation_criteria.md`, lists judge criteria, not participant-reported questions. Fewer than 8 sourced questions, so per the plan nothing was added and no question was invented.

## 5.0.0 — 2026-12-10

A rebuild for the December 2026 edition. The rebuild audit is in `docs/AUDIT.md`.

### Fixed in the October full-build rehearsal
A thin slice, a 518-row full run, one change record (E1), the test-fix gates and a clean-room package were run against the public October starter with an offline scripted adapter (no API key). Fixes:
- `score_sample.py --json-field`: JSON-in-cell columns (October `steps_json`) were scored as text, so key order alone counted as wrong. Now canonicalized; tested with a negative control.
- Build skill named the writer package `io/`, which shadows the standard library `io` module. Now `writer/`.
- `package_submission.py` rejected empty `__init__.py` files as "empty source". Marker files (`__init__.py`, `py.typed`, `.gitkeep`) are allowed; other empty files still fail. Tested both ways.
- Test-fix skill: a noise floor of 0 from a cached or offline adapter proves code determinism, not model stability; the skill now says to re-measure with live calls.
- Test-fix skill: how to handle `coupling_scan.py` hits on schema vocabulary (system ids): allowlist with provenance, never row ids, names or amounts.
- Confirmed working without change: `check_log.py` caught a per-turn entry missing `tool=`/`model=` and its User Prompt block; `adversarial_rows.py` + the engine kept injected rows from changing status; the clean-room check reproduced output.csv byte-for-byte.

### Changed
- One master skill (`hackerrank-orchestrate`) plus six phase skills: kickoff, build, test-fix, interview, selfscore, package. Each `SKILL.md` is ≤200 lines and ends with an exit gate naming the script that proves each check.
- Default architecture is now read-only tools → a model-driven tool loop → a strict `submit_*` answer → a deterministic rule engine → a gate. The old advice to use a loop "only when the task benefits" is removed.
- 24-hour clock with design capped at 2 hours, the first valid full CSV banked by hour 8, and an ownership protocol for the transcript and interview.
- `check_log.py` takes the log path, required fields and expected values as arguments or from `docs/CONTRACT.md`, instead of baked-in edition profiles.
- `preflight.py` and `rerun_diff.py` rewritten to read the contract; `rerun_diff.py` reports FIXED/BROKE/CHURN and applies a keep rule.
- `corpus_literals.py` renamed `coupling_scan.py`; `interview_drill.py` gains `--worst`.
- `package_submission.py` keeps every guarantee and adds secret and absolute-path scans plus an opt-in `--clean-room` replay with byte comparison.

### Added
- Scripts: `profile_data.py`, `score_sample.py`, `noise_floor.py`, `code_shape.py`, `adversarial_rows.py`.
- References: winner patterns (credited), edition contract history, transcript examples, failure modes from past runs, model adapters (Anthropic/OpenAI/Gemini), guardrails, answer patterns, rubric checks.
- Synthetic starter fixture and a pytest suite with a negative control for each checker; `tools/validate_skills.py`; trigger and behaviour evals; CI on Ubuntu and Windows × Python 3.10/3.13.

### Removed
- `orchestrate_toolkit/` (21 modules), wheel packaging, old docs, benchmarks, examples, integrations, the `evidence` and `toolkit` skills, and the root-level duplicate skill folder.

### Fixed during the October 2026 starter dry run
Walked kickoff and build gates against `interviewstreet/hackerrank-orchestrate-october26` (contract, data profile, DESIGN.md draft):
1. Kickoff ignored `AGENTS.md` behaviour rules other than logging (exact welcome text, exact submission URL, time remaining). Kickoff and the CONTRACT template now capture them.
2. "Sorted by case_id" with mixed-width ids (`case_99`, `case_100`) is ambiguous. `preflight.py` checks `"sorted_by_id": "natural" | "lexical"` (natural by default), and the trap is documented.
3. JSON inside a CSV cell (`steps_json`) was not checkable. `preflight.py` adds `json_columns`; inner rules are left to the participant's writer.
4. `NOT_APPLICABLE` was allowed but absent from all 32 samples. `profile_data.py --allowed` lists allowed values never seen in samples.
5. `profile_data.py --starter` printed 121 hint lines. These are now capped (`--max-hints`) with a count of the rest.
6. `profile_data.py` refused `--labels` on its own. Fixed.
7. README and problem statement disagreed on the report path (`code/evaluation/` vs `evaluation/`). Added as a documented trap.
8. Template location ≠ submission location (`dataset/output.csv` vs the repo root). Documented.
9. No guidance existed for perceptual evidence (PDFs, screenshots, SQL dumps) or list-shaped outputs. `architecture.md` now covers a cached perception pre-pass and engine-built step lists compared by the gate.
10. `editions.md` understated October's requirements (`evaluation_report.md` and `usage_report.md` were also required). Corrected.
11. `justification.md` assumed a justification column. It now covers evidence-id-only contracts.

## 4.x and earlier

The v4 evidence toolkit, v2 evidence companion and the original single skill. See git history before commit `5ff1480`.
