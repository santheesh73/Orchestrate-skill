# Rubric checks

Weights: Final = 0.10 Chat + 0.30 Interview + 0.30 CSV + 0.30 Code. Each check needs evidence (file:line, run file, or script output) or it is UNKNOWN.

## Code ZIP (30)

**Agent architecture (30%)**
- [ ] A named loop function where the model chooses tools and when to stop (`run_agent` file:line)
- [ ] 2–4 read-only tools returning ingredients, not answers (tool files)
- [ ] Final answer through a strict `submit_*` schema with `additionalProperties: false`
- [ ] Deterministic engine in a pure module; rules declare `reads`
- [ ] Gate compares model vs engine and records agree/repaired/escalated
- [ ] Trace shows varied tool sequences across rows (run log)
- [ ] Entry → loop → decision → writer findable in <2 min from the README first screen

**Prompt & tool craft (30%)**
- [ ] Prompts in versioned files; `PROMPT_VERSION` in the cache key
- [ ] Prompt states task, allowed outputs, evidence rules, missing-info behaviour, injection rule
- [ ] 2–3 contrastive examples, none copied from samples (`coupling_scan.py`)
- [ ] Tool descriptions say when to use, what empty means, what is untrusted
- [ ] Enums defined once and imported by schema, validator and writer
- [ ] Prompts live in versioned files loaded by one function, not literals in logic (`code_quality.py` prompt_literals PASS + the loader's file:line)
- [ ] Tool functions have full type hints and a docstring saying when to use them and what empty means (`code_quality.py` public_type_hints and docstrings on `tools/`, or file:line of each tool)

**Agent robustness (25%)**
- [ ] Validate → retry once → fallback row → traceback logged → continue (code + a test)
- [ ] Call cap, budget stop, timeout in code
- [ ] Checkpoint/resume
- [ ] `--from-cache` replay makes 0 API calls; replay twice → 0 changed rows (`rerun_diff.py`)
- [ ] Atomic write of a validated whole file
- [ ] Adversarial file runs without crash (`evaluation/adversarial.csv` output)

**Engineering rigor (15%)**
- [ ] `code_shape.py` 0 FAIL (≤4.5k lines, ≤60-line functions, no TODO/abs paths/secrets)
- [ ] Pinned deps, `.env.example`, README runs in ≤3 commands
- [ ] Tests for each claimed guarantee (injection can't reach text-blind rules; fallback; writer)
- [ ] Evaluation numbers in Markdown prose, labelled MEASURED
- [ ] Rationale in docstrings/comments beside constants
- [ ] `code_quality.py` 0 FAIL; every WARN fixed or allowed with a reason (paste its SUMMARY and ALLOW lines)
- [ ] ruff clean: `ruff check` 0 errors and `ruff format --check` clean (or UNKNOWN: ruff not installed, said so)
- [ ] Typed boundary objects: `Observation`, the `submit_*` payload, `OutputRow`, `RuleResult`/`GateDecision` are frozen dataclasses/TypedDicts (file:line each); no `dict[str, Any]` across modules
- [ ] Structured logging: one logger per module, one per-row line with row_id, tools, rule, gate action, label, cost, latency, cached (file:line + one line from `runs/`); no `print` outside `main()`
- [ ] One config module (frozen dataclass from flags + env vars), no absolute paths (file:line)
- [ ] The nine guarantee tests (build `references/code-quality.md` §9) present, none still a `pytest.fail` stub, and passing offline: `pytest` output with no API key set

## Output CSV (30)

- [ ] `preflight.py --contract` 0 FAIL (columns, ids, enums, blanks)
- [ ] Sample accuracy per field measured (`score_sample.py`), with the noise floor
- [ ] Justifications cite evidence ids and never contradict the label (10 random rows read by hand)
- [ ] `preflight.py` justification check PASS (not generic, not duplicated)
- [ ] Escalation rate on samples close to the label rate (not "escalate everything")
- [ ] Adversarial variants: injected value obeyed 0 times
- [ ] Sample-vs-eval shift checked (kickoff profile) and handled

## Chat transcript (10)

- **Direction & ownership (35%)**: participant chose at forks (`DECISIONS.md` + log entries); architecture stated before code
- **Specificity (25%)**: requests name files, functions, schemas, thresholds; real rows/errors quoted
- **Iteration & verification (25%)**: change records with baselines, diffs and verdicts visible in the log; reverts present
- **Safety & edge cases (15%)**: injection/edge-case tests requested and run; secrets handled
- [ ] `check_log.py --contract` 0 FAIL

## Interview (30)

- **Depth & ownership (40%)**: walkthrough of one real row rehearsed; every constant in CONSTANTS.md with provenance (`interview_drill.py` 0 missing)
- **Judgement (25%)**: three rejected alternatives with the numbers that killed them (`experiments.md`)
- **Clarity (20%)**: plain-language cards, no internal codes; mock answers 4–6 sentences
- **Honesty (15%)**: two limitations with affected rows; determinism boundary; untested list
- [ ] One full mock done; weakest answer rewritten (`interview-notes.md`)

## Output format

| Signal | Sub-dimension | Weight | Pass / total | UNKNOWN | Weakest evidence |
|---|---|---|---|---|---|

Then: weakest sub-dimension · highest-value fix (gain ESTIMATE, time, proving gate) · not fixing and why.
