---
name: hackerrank-orchestrate-test-fix
description: Hours 8–18 of HackerRank Orchestrate. Measure and improve a banked output.csv without fooling yourself - noise floor, sample scoring, one change at a time with a change record and a whole-output diff, error classes, ablation, justification quality, adversarial rows, sample-coupling and code-shape checks. Use when the user has a first full output.csv and asks to raise accuracy, fix wrong rows, check a regression, improve justifications, test injection/edge cases, or verify the zip is the right size. Do not use before a valid full CSV exists (use hackerrank-orchestrate-build) or outside Orchestrate.
---

# Test and fix (hours 8–18)

Precondition: a banked, preflight-clean full `output.csv`. If not, go back to the build skill.
Precedence: this edition's starter files win over this skill.

## The loop (detail: `references/change-record.md`)

Prompts: `../hackerrank-orchestrate/references/prompts.md` §05 (noise floor + baseline), §06 (one change), §07 (attack), §08 (justifications).

0. **Freeze the baseline.** Copy `output.csv` → `runs/baseline_<HHMM>.csv`. Score it:
   `score_sample.py output.csv <labels> --id-col <id> --field <f> --wrong-out runs/wrong.csv`
1. **Measure the noise floor once (first thing at hour 8).** Re-run ~30 sample rows cold (cache off) at least twice:
   `noise_floor.py runs/cold1.csv runs/cold2.csv --id-col <id> --field <f>`. A change that moves fewer rows than this is not evidence. A floor of 0 from an offline or temperature-0 cached adapter proves only the code is deterministic, not the model: re-measure with live calls before trusting a small gain.
2. **Find the systematic bug first.** Group `wrong.csv` by confusion pair. Split **Class A** (our code/rules: fix and re-grade from cache for free) from **Class B** (model misperception: prompt/tool change, paid re-run). One cause behind five rows beats five patches.
3. **Compute the ceiling:** how many rows this gap could fix. If the ceiling is under the noise floor, skip it.
4. **Write the change record** in `docs/experiments.md`: CHANGE / CLAIM / METRIC / BASELINE / RESULT / BLAST RADIUS / COUNTERFACTUAL / VERDICT.
5. **Make one change.** Re-run (from cache when it's Class A).
6. **Diff the whole output:** `rerun_diff.py runs/baseline.csv output.csv --id-col <id> --labels <labels> --field <f>`.
7. **Keep only if** the target metric improves by more than the noise floor **and** BROKE = 0 (or each broken row is explained by the stated reasoning). Otherwise revert. Record the verdict either way — rejected changes are interview material.
8. Bank the new best; update `docs/STATUS.md`.

## Optimize mode (detail: `references/optimize-mode.md`)

The loop above, script-driven and bounded. Prompt: `../hackerrank-orchestrate/references/prompts.md` §11.
1. **Prepare:** `split_samples.py` → `runs/split.json`; frozen baseline; `noise_floor.py --json-out runs/noise.json --mode live`. Create missing ones only with the participant's OK.
2. **Propose a queue** of 3–6 hypotheses from `references/optimization-levers.md`, each with a ceiling; drop items under the noise floor.
3. **The participant approves** (reorders, drops, adds); their choice and reason go in the queue header.
4. **Loop:** one change → `experiment.py` (Class A) or `prompt_ab.py` then `experiment.py` (Class B) → KEEP commits locally with `--git`; REVERT prints `git restore`, run only after the participant agrees.
5. **Stop** on: empty queue · 3 REVERTs in a row · all ceilings under the floor · time box (90 min) · budget · hour 18. Then `history.py --markdown`, bank, update STATUS.md, propose the next queue.

Keep rule: tune gain above the tune floor, check not dropping beyond the check floor, BROKE 0 or explained (`references/change-record.md`).

## Also in this phase

- **Justifications** (hours 14–18): `references/justification.md`. Evidence ids, uncertainty, escalation reasons, never contradicting the label. `preflight.py` flags blank/generic/duplicated text.
- **Edge cases & adversarial rows**: `references/edge-cases.md`. Generate with `adversarial_rows.py` into a separate file; check no crash, valid row per id, no injected value obeyed. Then delegate to the read-only `adversary` agent (installed by kickoff into `.claude/agents/`) for paths from untrusted text to a scored value; its findings are proposals the participant decides on.
- **Ablation**: switch off one component (e.g. the gate's citation check) and show its effect disappears. One good ablation is enough to discuss.
- **Overfitting guard**: `references/overfitting.md`. `coupling_scan.py --data dataset/*.csv --code <code> --spec problem_statement.md AGENTS.md`. A hit on schema vocabulary (system ids, category names used by every row) is not overfitting: put it in `docs/coupling_allowlist.txt` with a `#` comment giving its provenance, and pass `--allowlist`. Never allowlist a row id, a name or an amount.
- **Code shape**: `code_shape.py <shipped paths> --exclude 'analysis/*'` — ≤4.5k lines, no function >60 lines, no TODOs, abs paths or secrets. On failures, delegate to the read-only `simplifier` agent for a ranked cut list; the participant decides what to cut.
- **Code quality**: `code_quality.py <shipped paths> --exclude 'tests/*' --exclude 'analysis/*'` — no bare/silent excepts, no `print` outside `main()`, no unused imports, no generated files in source, ruff clean (rules: `../hackerrank-orchestrate-build/references/code-quality.md`). Prompt: `../hackerrank-orchestrate/references/prompts.md` §12. Fix every FAIL; decide each WARN with the participant (fix it, or allow it with a reason). A refactor must not change output: `rerun_diff.py` on the banked CSV shows 0 changed rows.
- **Evaluator and reports** (when the edition asks, e.g. December): `references/evaluator.md`; then `check_evaluation.py --cases <scored requests> --evaluation evaluation/evaluation.md --usage evaluation/usage_report.md --output output.csv` → 0 FAIL.
- **Determinism**: replay twice from cache → `rerun_diff.py` 0 changed rows.

## Scripts

| Script | Use |
|---|---|
| `preflight.py` | CSV vs `docs/CONTRACT.md`: columns/order, ids, enums, blanks, justification quality, encoding |
| `score_sample.py` (`--json-field <col>` compares JSON-in-cell columns after canonicalizing key order) | accuracy per field + confusions on sample labels; `--wrong-out` |
| `rerun_diff.py` | row diff, blast radius, FIXED/BROKE/CHURN, keep rule |
| `noise_floor.py` | label flips across repeated cold runs |
| `coupling_scan.py` | sample literals (ids, names, amounts) hardcoded in code |
| `code_shape.py` | size, long functions, TODOs, commented code, abs paths, secrets |
| `code_quality.py` | excepts, print, unused imports, type hints, names, params, nesting, complexity, magic numbers, duplicates, over-abstraction, generated files, prompt literals, docstrings, ruff; `--strict`, `--json`, allows with reasons |
| `split_samples.py` | tune/check holdout split (`runs/split.json`) |
| `experiment.py` | one loop round: run, preflight, score per part, diff, keep rule, change record, history |
| `prompt_ab.py` | Class B A/B with repeats, paired comparison, cost estimate, budget guard |
| `history.py` | session summary; `--markdown` writes `evaluation/iteration-summary.md` |
| `check_evaluation.py` | one verdict per scored case with a reason; usage report names models, calls, tokens, cost; counts match; no placeholders or secrets |
| `adversarial_rows.py` | injection/empty/garbled/contradictory/oversized/mixed-language variants, separate file |

All stdlib-only; `--help` on each; PASS/FAIL/UNKNOWN per check (`code_quality.py` adds WARN); non-zero exit on FAIL.

## Exit gate

| Check | Proof |
|---|---|
| Evaluation report from real runs (`evaluation/report.md`, numbers in prose, labelled MEASURED) | report + the run files it cites |
| Two runs agree within the noise floor | `noise_floor.py` / `rerun_diff.py` output |
| Contract clean | `preflight.py --contract docs/CONTRACT.md output.csv` → 0 FAIL |
| No sample coupling | `coupling_scan.py` → SUMMARY PASS |
| Code shape | `code_shape.py` → 0 FAIL |
| Code quality | `code_quality.py` → 0 FAIL; every WARN fixed or allowed with a reason (listed in its summary) |
| Adversarial file run without crash, no injected value obeyed | run log + rerun of `preflight.py` on the adversarial output |
| Every kept change has a record with a verdict | `docs/experiments.md` |
