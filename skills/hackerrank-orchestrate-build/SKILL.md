---
name: hackerrank-orchestrate-build
description: Hours 1–8 of HackerRank Orchestrate. Design and build the submission agent — read-only tools, a model-driven tool loop, a strict submit_* final answer, a deterministic rule engine, a gate, per-row failure handling, a replay cache and an atomic CSV writer — from a thin 3-row slice to a first valid full output.csv, banked by hour 8. Use after kickoff when the problem and contract are known, when writing DESIGN.md, prompts, tool schemas or provider adapters, or when the user asks "how should I architect this agent". Do not use for scoring/iteration (hackerrank-orchestrate-test-fix) or non-Orchestrate projects.
---

# Build (hours 1–8)

Precedence: this edition's `AGENTS.md`/`problem_statement.md` win. If they forbid or require something below, follow them and say so.

## Default architecture (detail: `references/architecture.md`)

```
tools/ (2–4 read-only)  ->  agent/loop.py::run_agent(row) -> Observation   (model picks tools; code caps calls/budget)
                                     |  final answer = submit_<x> tool, strict schema
decide/engine.py (pure rule table, each rule declares `reads`)  ->  decide/gate.py (diff, repair or reject; safety here)
                                     |
writer/csv_writer.py (exact columns, validate whole file, atomic rename)
```

This is the default because it scores on every code sub-line and gives the interview a clear answer to "where is the model called and what may it decide?". Only move away from it on a measured reason the participant states.

## Steps

### 1. Design, capped at 2 hours (hours 1–3)

Prompt: `../hackerrank-orchestrate/references/prompts.md` §02.

- Fill `assets/DESIGN.md` into `docs/DESIGN.md`: output field → source (observation / rule / constant), tools, schema, rule table with `reads`, gate, failure dispositions, cache key, budget.
- At each fork (tools, schema fields, model tiering, what the gate may repair), give the participant 2–3 options with tradeoffs and **let them choose**; log in `docs/DECISIONS.md`.
- Constants go in `docs/CONSTANTS.md` with provenance (SPEC / MEASURED / STANDARD / BOUND / JUDGEMENT) the moment they appear.
- At hour 3, freeze the design even if imperfect. Past runs lost the build to design overrun.

### 2. Thin slice: 3 rows end to end (hours 3–5)

Prompt: `../hackerrank-orchestrate/references/prompts.md` §03.

One tool, the loop, `submit_*`, a two-rule engine, the gate, the writer. Run 3 sample rows.

At this step copy the code-quality patterns from `assets/` (`solution-pyproject.toml` → `pyproject.toml`, `config.py.tmpl`, `logging_setup.py.tmpl`, `test_guarantees.py.tmpl` → `tests/test_guarantees.py`, `gitignore.tmpl` → `.gitignore`). Never overwrite: if a target exists, show the participant a merge diff. If the starter's rules forbid prepared code, skip them and follow `references/code-quality.md` only. Record either way in `docs/DECISIONS.md`. `preflight.py` on the 3-row output (contract columns). Then fill in.

### 3. Fill in and run everything (hours 5–8)

Prompt: `../hackerrank-orchestrate/references/prompts.md` §04.

- Tools: `references/tools.md`. Prompts: `references/prompts.md`. Guardrails: `references/guardrails.md`. Provider quirks: `references/model-adapters.md`.
- Write every file to `references/code-quality.md` (names, types, errors, logging, config, tests); replace each `test_guarantees.py` stub as its component lands.
- Per-row safety: validate → retry once → honest fallback/escalation row → log traceback → continue. Checkpoint per row; resume skips done ids.
- Cache: key `sha256(input + prompt_version + model)`; `--from-cache` replays with zero API calls.
- Cost per row logged; hard budget stop writes fallback rows for the rest, never a partial file.
- Run all sample rows, then all eval rows. `preflight.py --contract docs/CONTRACT.md output.csv`.
- **Bank it:** copy to `banked/output_<HHMM>.csv`, commit locally, note it in `docs/STATUS.md`.

## Code-shape targets (enforced by `code_shape.py` in test-fix)

- Shipped code ~2.5–4.5k lines; **no function over 60 lines**.
- Small named modules: `agent/`, `tools/`, `decide/` (pure, no I/O, no model), `writer/` (never `io/`, which shadows the stdlib module). No `utils.py` dumping ground.
- Entry point → loop → decision → writer findable in under 2 minutes; name them on the README's first screen.
- Analysis/profiling scripts live outside the shipped path.
- Key evaluation numbers written as Markdown prose (README or `evaluation/report.md`).
- README runs from a fresh venv in ≤3 commands; `.env.example`; pinned dependencies; secrets only from env vars.
- Rationale in docstrings and comments beside constants: the code judge reads source, not README claims.
- How each file is written (naming, types, errors, logging, config, lint, tests, no over-abstraction): `references/code-quality.md`, checked by `code_quality.py`.

## Assets

`assets/DESIGN.md`, `DECISIONS.md`, `CONSTANTS.md`, `FAILURE-MODES.md` (copy to the challenge repo's `docs/`), `README.md.tmpl` (copy to the repo root as `README.md`). Each has headers and one filled example line.

Code-quality patterns (thin-slice step, never overwrite): `assets/solution-pyproject.toml`, `assets/config.py.tmpl`, `assets/logging_setup.py.tmpl`, `assets/test_guarantees.py.tmpl`, `assets/gitignore.tmpl`. Patterns only: no domain rules, no model calls.

## Exit gate

| Check | Proof |
|---|---|
| `DESIGN.md` agreed with the participant (decisions theirs) | `docs/DECISIONS.md` entries |
| One command writes `output.csv` for every sample row | `preflight.py --contract docs/CONTRACT.md` → 0 FAIL on the sample run |
| Same command for every eval row | `preflight.py … output.csv` → 0 FAIL |
| Replay works | second run with `--from-cache` makes 0 API calls; `rerun_diff.py` shows 0 changed rows |
| Banked copy saved | `banked/output_<HHMM>.csv` + STATUS.md line |
| Log still valid | `check_log.py --contract docs/CONTRACT.md` |

Then go to `hackerrank-orchestrate-test-fix`. Start `hackerrank-orchestrate-interview` by hour 14.
