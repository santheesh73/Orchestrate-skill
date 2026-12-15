# Orchestrate-skill

**Claude Code skills for HackerRank Orchestrate: a 24-hour plan with phase gates, the agent architecture top finishers converged on, and stdlib checker scripts for your log, CSV, code and package.**

Unofficial; not affiliated with HackerRank. These skills claim no rank of their own. Your score depends on what you build and how you explain it.

## Install (2 commands)

```bash
git clone https://github.com/santheesh73/Orchestrate-skill.git
cd Orchestrate-skill && ./install.sh          # Windows: .\install.ps1   (add --agents / -Agents to also copy to ~/.agents/skills)
```

## First message to send Claude Code in the starter repo

```text
This is the HackerRank Orchestrate starter. Use the hackerrank-orchestrate skill.
Start with kickoff: read AGENTS.md first and set up log.txt exactly as it says, verify it with
check_log.py, then extract the output contract into docs/CONTRACT.md and profile the data.
No solution code yet. At every design fork give me options and let me choose.
```

## Phases and gates

| Hours | Skill | Exit gate (proved by) |
|---|---|---|
| 0–1 | [`hackerrank-orchestrate-kickoff`](skills/hackerrank-orchestrate-kickoff/SKILL.md) | log valid (`check_log.py`) · `CONTRACT.md` · data profiled (`profile_data.py`) · archetype chosen by you |
| 1–8 | [`hackerrank-orchestrate-build`](skills/hackerrank-orchestrate-build/SKILL.md) | `DESIGN.md` agreed by hour 3 · valid full `output.csv` (`preflight.py`) · banked copy |
| 8–18 | [`hackerrank-orchestrate-test-fix`](skills/hackerrank-orchestrate-test-fix/SKILL.md) | tune/check split (`split_samples.py`) · every change through `experiment.py` (keep rule: tune gain > noise floor, check held) · `history.py` summary · `coupling_scan.py` + `code_shape.py` pass · `code_quality.py` 0 FAIL, each WARN fixed or allowed with a reason |
| 14–20 | [`hackerrank-orchestrate-interview`](skills/hackerrank-orchestrate-interview/SKILL.md) | every constant has provenance (`interview_drill.py`) · one full mock · weakest answer rewritten |
| ~18 | [`hackerrank-orchestrate-selfscore`](skills/hackerrank-orchestrate-selfscore/SKILL.md) | every check cites file:line or UNKNOWN · one highest-value fix |
| 20–22 | [`hackerrank-orchestrate-package`](skills/hackerrank-orchestrate-package/SKILL.md) | clean-room replay reproduces `output.csv` byte-for-byte (`package_submission.py --clean-room`) |
| always | [`hackerrank-orchestrate`](skills/hackerrank-orchestrate/SKILL.md) (start here) | scoring, clock, hard rules, ownership protocol, failure routing |

---

## What each skill does

- **hackerrank-orchestrate** (master). Scoring with every sub-weight, the 24-hour clock (design capped at 2 hours; first valid full CSV banked by hour 8), the working files (`docs/STATUS.md`, `CONTRACT.md`, `DESIGN.md`, `DECISIONS.md`, `CONSTANTS.md`, `FAILURE-MODES.md`, `experiments.md`), 12 hard rules, the ownership protocol for the transcript and interview, and a failure-routing table. References: rubric, winner patterns, editions, transcript examples, behind-schedule cuts, past failure modes.
- **kickoff.** Logging exactly per `AGENTS.md`, contract extraction, data profiling, archetype choice.
- **build.** The default architecture: 2–4 read-only tools → a model-driven loop (`run_agent`) → a strict `submit_*` answer → a deterministic rule engine with `reads` sets → a gate that enforces safety → per-row fallback, replay cache, atomic writer. Model-agnostic adapters (Anthropic, OpenAI, Gemini), prompt and tool templates, guardrails, code-shape targets, and templates for your docs and README.
- **Code quality** (build, [`references/code-quality.md`](skills/hackerrank-orchestrate-build/references/code-quality.md)): how each file is written — naming, types, separation without over-abstraction, errors, logging, config, functions, lint, the nine guarantee tests, dependencies, hygiene, comments, TS/JS — each rule with its rubric line, a BAD→GOOD snippet and its check; plus copy-in patterns (ruff/pytest config, config, logging, failing test stubs, gitignore).
- **test-fix.** Noise floor, one-change-at-a-time change records, whole-output diffs, error classes, justification quality, adversarial rows, overfitting guards.
- **Optimize mode** (test-fix): a bounded loop over a hypothesis queue you approve, using the levers playbook; stops on an empty queue, 3 reverts in a row, ceilings under the noise floor, the time box, the budget, or hour 18.
- **interview.** Questions grounded in your code, the walkthrough of one input, the four-beat answer pattern, a never-claim list, and a one-question-at-a-time mock.
- **selfscore.** Rubric checks per signal, each with evidence or UNKNOWN; names the weakest sub-dimension and the single best fix.
- **Enforcement kit** (kickoff, opt-in): `install_enforcement.py` merges deny rules for `AGENTS.md`, `.env` and `banked/`, a Stop gate (`check_log.py` + `preflight.py`) and a code-shape warning hook into the starter's `.claude/`.
- **Read-only subagents** (installed by the kit): `adversary` (test-fix attacks), `simplifier` (cut list before freeze), `judge` (mock interviewer that can't read your notes).
- **Prompt pack** (master, `references/prompts.md`): 12 paste-ready prompts in your voice, each with a verification step and a follow-up for when it goes wrong.
- **Contract draft** (kickoff): `draft_contract.py` turns the sample output into `docs/CONTRACT.draft.md` with every field INFERRED, for you to confirm and rename.
- **package.** Explicit-list `code.zip` with a SHA-256 manifest, secret/absolute-path scans, a clean-room replay, and a release checklist. Uploading stays your action.

## Scripts (Python 3.10+, standard library only, `--help` on each, PASS/FAIL/UNKNOWN output, non-zero exit on FAIL)

| Script | Skill | Checks |
|---|---|---|
| `check_log.py` | kickoff | log entries, required fields (`tool=`, `model=`), placeholder/model-as-tool values, prompt blocks, order, secrets |
| `draft_contract.py` | kickoff | drafts `docs/CONTRACT.draft.md` from the sample output (columns, ids, row relation, allowed values, JSON block); never writes `CONTRACT.md` |
| `install_enforcement.py` | kickoff | installs/merges hooks, deny rules and agents into `.claude/`; never overwrites; `--dry-run` |
| `profile_data.py` | kickoff | row counts, label distribution, missing values, id uniqueness, sample-vs-eval shift, contract hints from the starter |
| `preflight.py` | test-fix | CSV vs `CONTRACT.md`: columns/order, ids, enums, blanks, justification quality, encoding |
| `score_sample.py` | test-fix | accuracy per field and confusions on sample labels |
| `rerun_diff.py` | test-fix | row diff, blast radius, FIXED/BROKE/CHURN, keep rule |
| `noise_floor.py` | test-fix | label flips across repeated cold runs; `--json-out runs/noise.json` |
| `split_samples.py` | test-fix | deterministic tune/check holdout split of the sample rows, stratified, hash-locked |
| `experiment.py` | test-fix | one loop round in one command: run, preflight, score tune/check, diff, keep rule, change record, history row |
| `prompt_ab.py` | test-fix | Class B A/B: repeated live runs on the same rows, paired comparison, cost estimate and budget guard |
| `history.py` | test-fix | the session's accuracy story; `--markdown` writes a MEASURED `evaluation/iteration-summary.md` |
| `coupling_scan.py` | test-fix | sample literals hardcoded in code |
| `code_shape.py` | test-fix | shipped size, functions >60 lines, TODOs, commented code, absolute paths, secrets |
| `check_evaluation.py` | test-fix | one verdict per scored case with a reason; usage report names models, calls, tokens, cost; counts match; no placeholders or secrets |
| `package_transcript.py` | package | builds `agent-trace.zip` and `chat_transcript.zip` (December): auth-file, secret and root-entry checks, no overwrite |
| `profile_sqlite.py` | kickoff | tables, columns, row counts, shared join keys and media types for SQLite datasets, read-only |
| `code_quality.py` | test-fix | how each file is written: bare/broad excepts, print, unused imports, type hints, banned names, params, nesting, complexity, magic numbers, duplicates, over-abstraction, generated files, prompt literals, docstrings, ruff; allows need a reason; `--strict`, `--json`; WARN level |
| `adversarial_rows.py` | test-fix | injection/empty/garbled/contradictory/oversized/mixed-language variants in a separate file |
| `interview_drill.py` | interview | questions from your constants, thresholds, orderings and worst rows |
| `package_submission.py` | package | contract-checked bundle, manifest, scans, clean-room replay |

Scripts read the contract from a fenced `json contract` block in your `docs/CONTRACT.md` (format in the kickoff skill), or from flags.

## Before the event

- [ ] Install: `bash install.sh` (or `install.ps1`).
- [ ] Run the trigger eval in [`evals/run_triggers.md`](evals/run_triggers.md) (10 minutes) and save `evals/results-YYYY-MM-DD.md`.
- [ ] Read [`failure-modes.md`](skills/hackerrank-orchestrate/references/failure-modes.md).
- [ ] One timed rehearsal on `interviewstreet/hackerrank-orchestrate-september26`: kickoff to a banked, preflight-clean CSV, with the enforcement kit installed. Add any new failure as F8+ in `failure-modes.md`.

## FAQ

**Does it write my solution?** No. It plans, checks and pushes back. Your coding agent builds what you decide, and the transcript shows you deciding.

**Which model provider?** Any. Nothing is hardcoded; the build skill covers Anthropic, OpenAI and Gemini differences.

**The starter says something different.** The starter wins. The skills say so explicitly.

**Do the scripts run my code?** Only `package_submission.py --clean-room`, and only when you pass it. The hooks run the skill's own checkers on your log and CSV; they never run your solution.

## Development

```bash
python -m pytest            # tests run against tests/fixtures/starter_synthetic
ruff check .
python tools/validate_skills.py
```

See [CHANGELOG.md](CHANGELOG.md), the rebuild audit in [docs/AUDIT.md](docs/AUDIT.md), and credits in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). MIT licensed ([LICENSE](LICENSE)).
