---
name: hackerrank-orchestrate
description: START HERE for HackerRank Orchestrate, the 24-hour solo AI-agent hackathon scored on code.zip, output.csv, the AI chat transcript (log.txt) and a 30-minute AI judge interview. Use when the user mentions Orchestrate, opens a starter repo with AGENTS.md + problem_statement.md + log.txt logging, asks how the event is scored, how to spend the 24 hours, what to do next, or is behind schedule. Also trigger on short informal messages such as "hackerrank challenge mail came", "orchestrate starter cloned", "the hackathon problem is out", "submission due soon" or "AI judge call soon". Routes to the phase skills (kickoff, build, test-fix, interview, selfscore, package) and holds the clock, hard rules, failure routing and the ownership protocol that lifts the transcript and interview scores. Do not use for other hackathons, generic agent building, or ordinary coding with no Orchestrate context.
---

# HackerRank Orchestrate — master plan

Precedence: this edition's `AGENTS.md`, `problem_statement.md` and the live challenge page override everything here. When they disagree with this skill, follow the starter and say so in one line.

## How it is scored (detail: `references/rubric.md`)

**Final = 0.10 Chat + 0.30 Interview + 0.30 Output CSV + 0.30 Code ZIP.** Ties: Interview, then Code, CSV, Chat.

| Signal | Sub-weights | What raises it |
|---|---|---|
| Code ZIP | architecture 30 · prompt & tool craft 30 · robustness 25 · rigor 15 | A visible tool loop, strict schemas, a deterministic gate, per-row failure handling. Only behaviour in source counts. |
| Output CSV | per-row accuracy vs hidden gold + safety on adversarial rows | Right label **and** an evidence-citing justification (weak or contradictory ones were capped near 70) |
| Chat | direction & ownership 35 · specificity 25 · iteration & verification 25 · safety 15 | The participant chooses, names files/thresholds, measures, reverts |
| Interview | depth & ownership 40 · judgement 25 · clarity 20 · honesty 15 | Concrete file/number/row in every answer, a tradeoff, and a limitation |

Every Top 10 finisher was top-quartile on all four. **Balance beats a peak.**

## Phase skills

| Hours | Run skill | Exit gate (proved by) |
|---|---|---|
| 0–1 | `hackerrank-orchestrate-kickoff` | log valid (`check_log.py`), `docs/CONTRACT.md` written, data profiled (`profile_data.py`), archetype chosen by the participant |
| 1–8 | `hackerrank-orchestrate-build` | `DESIGN.md` agreed; one command writes a valid `output.csv` for all sample rows, then all eval rows (`preflight.py`); banked copy saved |
| 8–18 | `hackerrank-orchestrate-test-fix` | evaluation report from real runs; two runs agree within the noise floor (`noise_floor.py`); `coupling_scan.py` + `code_shape.py` + `code_quality.py` pass |
| 14–20, parallel | `hackerrank-orchestrate-interview` | every constant has provenance; one full mock done; weakest answer rewritten |
| ~18 and pre-submit | `hackerrank-orchestrate-selfscore` | every check cites file:line or is UNKNOWN; one highest-value fix named |
| 20–22 | `hackerrank-orchestrate-package` | `package_submission.py --clean-room` reproduces `output.csv` byte-for-byte |

## The 24-hour clock

- **0–1 kickoff.** Contract first. No code.
- **1–3 design.** Hard cap: 2 hours. Past designs overran and cost the build (see `references/failure-modes.md` F1). At 3:00, freeze `DESIGN.md` even if imperfect.
- **3–8 thin slice, then full run.** 3 rows end to end first, then everything. **First valid full CSV by hour 8, banked** (`banked/output_HHMM.csv` plus a local commit).
- **8–14 measure and fix.** Noise floor first, then one change at a time. Propose the first optimize-mode queue **no later than hour 9** (test-fix skill).
- **14–18 justifications, determinism, adversarial rows.**
- **14–20 interview prep** in parallel with the above.
- **~18 self-score.** Fix the weakest sub-dimension, not the favourite one.
- **20–22 clean-room package.**
- **22–24 buffer.** No new features. Only fixes for a FAIL from a gate.

Re-plan the clock once the problem is known; write the adjusted clock into `docs/STATUS.md`.

## Working files in the challenge repo

Create these in `docs/` at kickoff (templates in the build skill's `assets/`):

| File | Holds | Updated |
|---|---|---|
| `STATUS.md` | phase, last gate passed, latest MEASURED numbers, next step | at every gate (survives a context reset; read it first after one) |
| `CONTRACT.md` | exact output contract + the ```json contract``` block scripts read | kickoff; on any spec re-read |
| `DESIGN.md` | tools, loop, schema, rule table, gate, failure handling | design; on architecture changes |
| `DECISIONS.md` | each fork: options, who chose, why | every fork |
| `CONSTANTS.md` | every constant with provenance SPEC/MEASURED/STANDARD/BOUND/JUDGEMENT | when a constant appears |
| `FAILURE-MODES.md` | known failure → handling → test | build/test-fix |
| `experiments.md` | change records and the noise floor | every change |

## Hard rules

1. **Contract first.** Read `AGENTS.md` before anything; log exactly as it says, from the first turn.
2. **Agent tool loop, model as investigator.** Read-only tools, model chooses calls, final answer through a strict `submit_*` schema. Not a fixed pipeline with LLM calls.
3. **Model describes, code decides.** Typed booleans/enums with source ids; a deterministic rule table computes the scored values. Never branch on free-text truthiness.
4. **Ground every claim in evidence opened this run.** A citation counts only if the agent's tool trace opened it.
5. **Samples motivate or falsify; the domain justifies.** No rule exists only because it fixes a sample row.
6. **One change at a time,** with a change record and a whole-output diff (`rerun_diff.py`).
7. **One bad row never kills the run:** validate → retry once → honest escalation/fallback row → log the traceback → continue → atomic write.
8. **Deterministic given the cache.** Say the boundary: fresh model calls vary.
9. **Secrets only from environment variables.** `.env.example`, never `.env`, in the zip.
10. **Label every number** VERIFIED / MEASURED / INFERRED / UNKNOWN. UNKNOWN is never a pass.
11. **Keep a banked submission** that passed preflight; never overwrite it.
12. **Never edit the starter `AGENTS.md`.** If `CLAUDE.md` is `@AGENTS.md`, append below that line.

## Ownership protocol (Chat 10% + Interview 30%; detail and examples: `references/transcript.md`)

Paste-ready prompts in the participant's voice for the ten key moments: `references/prompts.md`.

The transcript scores how the participant directed the AI. Claude must make that direction visible:

- **At every design fork, offer 2–3 options with tradeoffs; the participant chooses.** Record it in `DECISIONS.md` as theirs. Never pick silently.
- **State the plan before building:** files, function names, schema fields, thresholds, and how it will be verified.
- **Quote real errors and real rows** (id + value), never paraphrase "some rows failed".
- **Push back on over-building:** a second agent, a framework, a new module after hour 18. Say what it costs on the clock.
- **Ask one sharp question when a prompt is vague,** instead of guessing.
- **After every change, report the measured delta** and whether it beat the noise floor; recommend keep or revert.
- **When a hook blocks, fix the cause.** Never remove a hook or create `docs/.gate-off` silently; the gate-off file is an emergency the participant chooses and records in `DECISIONS.md` (`../hackerrank-orchestrate-kickoff/references/enforcement.md`).
- **Explain so the participant can repeat it in the interview,** in plain words, no internal codes.

## Failure routing

| Symptom | Go to |
|---|---|
| Starter arrived, nothing done | kickoff skill |
| `log.txt` check fails or the path is unclear | `../hackerrank-orchestrate-kickoff/references/log-format.md` |
| Unsure which architecture | `../hackerrank-orchestrate-build/references/architecture.md`, `../hackerrank-orchestrate-kickoff/references/archetypes.md` |
| No valid full CSV at hour 8 | `references/behind-schedule.md`, then build thin slice |
| Accuracy stuck, changes don't help | optimize mode: `../hackerrank-orchestrate-test-fix/references/optimize-mode.md`, `../hackerrank-orchestrate-test-fix/references/optimization-levers.md`; also `overfitting.md` |
| Justifications generic | `../hackerrank-orchestrate-test-fix/references/justification.md` |
| Model obeys injected text | `../hackerrank-orchestrate-build/references/guardrails.md` |
| Provider/tool-calling quirks, cache misses | `../hackerrank-orchestrate-build/references/model-adapters.md` |
| Can't explain a constant or a row | interview skill, `interview_drill.py` |
| Unsure where points are lost | selfscore skill |
| Package not reproducible | package skill |
| Repeating a past mistake | `references/failure-modes.md` |
| New edition, contract changed | `references/editions.md` |

## References

`rubric.md` (weights and what each sub-line rewards) · `winner-patterns.md` (what top finishers built, credited) · `editions.md` (past contracts and how they drifted) · `transcript.md` (ownership examples) · `prompts.md` (12 paste-ready prompts) · `behind-schedule.md` (cut order) · `failure-modes.md` (this participant's past losses).
