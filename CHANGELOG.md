# Changelog

## 5.0.0 — 2026-12-10

A rebuild for the December 2026 edition. The rebuild audit is in `docs/AUDIT.md`.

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
