# Changelog

## 5.4.0 — 2026-12-15

Adds the December 2026 edition, which the skill had not seen. The public starter (`interviewstreet/hackerrank-orchestrate-december26`, commit of 2026-12-12) changed the contract in ways that would have cost points: three uploads with a nested archive, an evaluator with one verdict per case, SQLite and media inputs, and a time cutoff on evidence.

### Added
- **`editions.md`**: the December row and "December drift", each item VERIFIED from the starter's `AGENTS.md`, `problem_statement.md`, `SUBMISSION.md`, `agent_trace_instructions.md` and `output_json.md`.
- **`check_evaluation.py`** (test-fix): one verdict per scored `case_id` with a reason; the usage report names models, calls, input/output/total tokens, per-request averages and costs; a stated request count matches the scored cases; optional output row coverage; no placeholders or secrets. It proves completeness, not that the figures are true. Why: December makes the evaluator and the usage report required code-zip contents, and both were unchecked.
- **`references/evaluator.md`** (test-fix): how to build the evaluator as code (evidence, reasoning, decision stages), what one verdict entry looks like, and a planted-defect rule.
- **`package_transcript.py`** (package): stages and checks `agent-trace/<tool>/...`, refuses auth or config files, nested archives, files outside a tool folder and likely secrets, then builds `agent-trace.zip` and `chat_transcript.zip` whose root entries are exactly `log.txt` and `agent-trace.zip`. No overwrite without `--force`; `--check-only` writes nothing; prints `TRANSCRIPT BUILT`.
- **`profile_sqlite.py`** (kickoff): read-only tables, columns, row counts, sample rows, shared join keys and media counts. Why: the existing profiler only reads CSV and December ships seven SQLite files.
- **`preflight.py`** `json_compact` and `line_endings` contract keys: compact single-line JSON cells and LF-only files.
- Archetype **Allocate / plan under constraints**; failure modes **F8** (evidence after the cutoff) and **F9** (incomplete or leaky transcript upload), both labelled ANTICIPATED.
- Interview: the judge's official flow (pitch, framing and failure modes, deep-dive, production and monitoring, AI-tool use) from HackerRank's description, mapped to sub-weights. Not participant-reported questions: the search found none.
- Tests: `test_december.py` (21 tests, a planted defect and a clean case for each check).

### Notes
- The December judge outline comes from search-result text about HackerRank's blog; the page was not fetched (host blocked here), so it is marked INFERRED.
- Not changed: the `--profile cli` flag chosen earlier for the skill's own printing scripts is still the file-level allows from 5.3.0.

## 5.3.0 — 2026-12-10

Adds rules and checks for how each shipped file is written, so the code Claude writes during the event reads like a careful senior engineer wrote it, and a script proves it. Existing scripts keep their behaviour.

### Added
- **`build/references/code-quality.md`**: 13 sections (naming; types and typed data; separation without over-abstraction, with the 2-minute path; error handling; logging; configuration and constants; functions; lint and format; the nine required tests; dependencies; repo hygiene; comments; TypeScript/JavaScript), each with the rule, the rubric line it serves, a BAD → GOOD snippet in Orchestrate terms and how it is checked, closing with a one-screen checklist. Why: the code judge reads only the source (architecture 30, prompt & tool craft 30, robustness 25, rigor 15), and HackerRank's guidance names readable code, visible decision points, separation without over-abstraction and no generated files in source. The skill had size rules but nothing on how each file is written.
- **Copy-in patterns** in `build/assets/`: `solution-pyproject.toml` (ruff `E,F,W,I,B,UP,SIM,RUF` at 100 columns + pytest), `config.py.tmpl` (frozen dataclass from flags + env vars), `logging_setup.py.tmpl` (one structured JSON line per row, logs in `runs/`, never `log.txt`), `test_guarantees.py.tmpl` (the nine guarantees as `pytest.fail` stubs that cannot pass by accident, even under `python -O`), `gitignore.tmpl`. Patterns only: no domain rules, no model calls. Copied at the thin-slice step, never over an existing file (merge diff instead), skipped if the starter forbids prepared code; recorded in `DECISIONS.md`.
- **`test-fix/scripts/code_quality.py`** (+ sibling `quality_checks.py`), stdlib only: `bare_except`, `broad_except` (`--boundary`, default `agent/runner.py::run_row`), `print_calls`, `unused_imports`, `public_type_hints`, `banned_names`, `too_many_params`, `nesting_depth`, `complexity` (WARN > 10, FAIL > 15), `magic_numbers`, `duplicate_blocks`, `over_abstraction` (one-method stateless classes, ABC/Protocol with one implementation, pass-through wrappers), `generated_in_source`, `prompt_literals`, `docstrings`, `syntax`, `ruff` (UNKNOWN when ruff is absent) and `allows`. Python exact via `ast`/`tokenize`; JS/TS by regex, labelled APPROX. `--strict`, `--json`, `--only`, `--list-checks`; ruff runs with `--no-cache` so the check never writes into the checked tree; findings capped at 10 per check with a fix hint pointing to the doc section; exit 1 only on FAIL. A separate script rather than more `code_shape.py` flags, because it needs WARN levels, allows and a different exit rule, and the hook calls the cheap checks on their own. Why: rules in prose are skipped at hour 20; a check is not.
- **Allows**: `# quality: allow <check> — <reason>` on the line, the comment line above, or the `def` line; `# quality: allow-file <check> — <reason>` in the module header. No reason, an unknown check or a misplaced allow-file is rejected; unused allows are flagged; every allow in use is listed in the summary, so each is one you can defend in the interview.
- Prompt pack **§12 Code quality pass** in the participant's voice, with a follow-up for a refactor that changes output. Three interview questions in `judge-topics.md` (dataclass at the model boundary, where an exception can escape, why no framework) with answer patterns that cite file:line.
- Tests (154 → 215): `test_code_quality.py` with fixtures in `tests/fixtures/quality/` (`good_code/`, `bad_code/` with one planted defect per check, `allowed/`, `js/`): a negative and a clean control for every check, allows, `--boundary`, `--strict`, `--json`, ruff missing, ruff leaves no cache in the checked tree, git-ignored generated files, timing, template parsing and failing stubs, doc/code consistency of check names and sections; two hook tests.

### Changed
- Test-fix exit gate: `code_quality.py` → 0 FAIL, every WARN fixed or allowed with a reason, and a refactor shows 0 changed rows in `rerun_diff.py`. Master and README phase rows updated.
- `hook_code_shape.py` also runs `code_quality.py --only bare_except,print_calls,unused_imports,public_type_hints` on the edited file. Still warn-only, now 4 s per script; the Stop hook is unchanged so turns stay fast.
- `simplifier` ranks deletions from `code_quality.py --json` (over_abstraction, duplicate_blocks, complexity, unused_imports).
- Selfscore `rubric-checks.md`: code_quality, ruff, typed boundary objects, structured logging, config module, the nine offline tests; versioned prompt files and typed, documented tools. Package `release-checklist.md`: `ruff format --check`, code_quality 0 FAIL, no generated files in the zip, offline tests pass from the clean-room unzip.
- `architecture.md` shows the per-row boundary as `run_row` (the one broad except); `guardrails.md` maps its five tests onto the nine; `model-adapters.md` says the Adapter Protocol needs two implementations (live + cache replay), matching `over_abstraction`.
- Prompt counts in the README and master skill corrected to 12.

### Fixed
- `code_quality.py` and `code_shape.py` crashed on Windows when a checked path and the working directory were on different drives (`os.path.relpath` raises `ValueError`; seen in CI with the temp dir on C: and the checkout on D:). Both now fall back to the path as given. Regression test: `test_paths_on_another_windows_drive_do_not_crash`.

### Decisions (participant's)
- D1: existing scripts were not refactored. They carry 16 allow comments with reasons (11 functions over complexity 15; `print` in 5 CLI scripts whose stdout is their report). Their WARNs stay visible.
- D2: `generated_in_source` FAILs only when a generated path is not git-ignored (`git check-ignore`; with no repository, presence alone FAILs).
- D3: an Adapter Protocol counts as justified with two implementations, live and cache replay.
- D4: guarantee stubs use `pytest.fail` rather than `assert False` (stripped by `-O`, flagged by ruff B011).
- `banked/` is not in the gitignore template: the build step commits banked outputs locally. It stays outside `code/`.

## 5.2.0 — 2026-12-10

Turns the manual test-fix loop into a measured, script-driven optimization loop that guards against overfitting and keeps the participant in charge. Existing scripts keep their default behaviour.

### Added
- **`split_samples.py`**: deterministic tune/check split of the labelled samples (`--seed`, `--check-frac`, optional `--stratify`; labels with fewer than 3 rows stay in tune). Writes `runs/split.json` with a hash of both input files and refuses to overwrite without `--force`. Why: with only ~30 labelled rows, every fix tuned on all of them looks like progress; a held-out check part is the only overfitting signal available during the event.
- **`experiment.py`**: one loop round in one command. It refuses without a baseline or with a stale split hash, runs your agent command under a timeout (never over the baseline), runs preflight (a contract FAIL is an automatic REVERT), scores tune/check/all, diffs against the baseline, applies the keep rule, appends a full change record to `docs/experiments.md` and a row to `runs/history.csv`, and prints a 6-line summary. It never edits code. `--git` (opt-in) refuses on a dirty tree, commits locally on KEEP, and only prints the `git restore` command on REVERT. Why: the change-record discipline was being skipped under time pressure because it was manual.
- **`prompt_ab.py`**: measures Class B (model-side) changes with k interleaved live repeats per variant on the same rows: per-variant accuracy (mean, min–max), stability (flips between repeats), paired wins/losses, cost. B is adopted only if its worst repeat beats A's best by more than the noise floor or its paired wins exceed losses by more than the floor; otherwise "no evidence", so keep the cheaper or simpler variant. A cost estimate needs `--yes`; `--max-cost` stops the run. Why: prompt edits were the most expensive and least measured changes.
- **`history.py`**: experiment count, kept/reverted, tune/check/all progression with best-so-far, an ASCII sparkline of check accuracy, cost, top kept changes and top rejected ideas with the number that killed each. `--markdown` writes `evaluation/iteration-summary.md` labelled MEASURED. Why: code judges read Markdown, and the same numbers are a ready interview answer.
- **`references/optimization-levers.md`**: 10 error patterns mapped to the levers to try first, each with why, cost, class, how to measure, risk and when not to use it, plus the hypothesis-queue format.
- **`references/optimize-mode.md`** and an "Optimize mode" section in test-fix: Prepare → propose a queue → the participant approves it (logged with a reason) → loop → stop conditions → summary, bank, next queue proposed but not run. Hard limits: no per-row prompt or rule edits, no label or dataset edits, no split or noise-floor changes mid-loop, preflight always.
- Prompt pack §11 "Start optimize mode", in the participant's voice.
- `build/assets/experiments.md` template with the queue table.
- Tests: `test_optimize.py` with a fake agent (`tests/fixtures/fake_agent.py`) that injects wrong labels, flip noise, crashes, contract breaks and cost lines; a negative control for every keep-rule branch, `--git` on a dirty tree, the budget guard, and a docs check that every lever names an existing script.

### Changed
- `score_sample.py`, `rerun_diff.py`: `--split runs/split.json --part tune|check|all` (default `all`, so earlier behaviour is unchanged).
- `noise_floor.py`: `--json-out` writes `runs/noise.json` (flips per field, flipping ids, rows, date, `--mode cached|live`); a floor not measured live prints UNKNOWN, and `experiment.py` warns when it was measured from cache (that proves code determinism, not model stability).
- Keep rule (`change-record.md`): KEEP only if the tune gain beats the noise floor, check does not drop by more than its floor, and no BROKE row is unexplained. A tune gain with a check drop is REVERT (overfitting).
- Master skill: first optimize-mode queue no later than hour 9; "Accuracy stuck" routes to optimize mode.
- README: the new scripts, optimize mode, and the test-fix gate.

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
