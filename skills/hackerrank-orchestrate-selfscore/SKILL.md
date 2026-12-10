---
name: hackerrank-orchestrate-selfscore
description: Self-score a HackerRank Orchestrate submission against the official four-signal rubric (code zip, output CSV, chat transcript, AI judge interview) and their sub-weights, citing a file:line or run artifact for every check, then name the weakest sub-dimension and the single highest-value fix for the time left. Use around hour 18 and again before packaging, or when the user asks "where am I losing points", "score my submission" or "what should I fix next". Do not use to predict an official score or rank, or outside Orchestrate.
---

# Self-score (hour ~18, and pre-submit)

Every Top 10 finisher was top-quartile on all four signals. The point of this pass is to find the **weakest** sub-dimension, not to admire the strongest.

## Steps

1. Read `docs/STATUS.md`, `docs/CONTRACT.md`, the code, the latest run outputs and `log.txt`.
2. Walk `references/rubric-checks.md` signal by signal. For each check write `PASS`, `FAIL` or `UNKNOWN` with **evidence**: a `file:line`, a run artifact path, or a script output line. No evidence → UNKNOWN. UNKNOWN is never counted as a pass.
3. Run the scripts the checks name (`preflight.py`, `check_log.py`, `code_shape.py`, `coupling_scan.py`, `noise_floor.py`, `interview_drill.py`) rather than judging by eye.
4. Per sub-dimension, estimate the share of checks passed, weight it by its sub-weight, and label the figure **ESTIMATE**.
5. Output:
   - a table: signal · sub-dimension · weight · checks passed / total · UNKNOWN count · weakest evidence
   - **the weakest sub-dimension** (largest weighted shortfall)
   - **the single highest-value fix** that fits the time left: expected gain (estimate), time cost, the gate that proves it
   - what you chose **not** to fix and why
6. Write the result to `docs/STATUS.md` and make the fix next (via test-fix, interview or package skills).

## Rules

- Estimates are practice figures. Never present them as a predicted official score or rank.
- Score the code from **source**, as the judge does: README claims without code behind them earn nothing.
- Score the transcript from `log.txt` as it stands; never propose rewriting history.
- Prefer a fix that moves a 30-weight signal's weak line over polishing a strong one.

## Optional deeper judge

`jash0803/hackerrank-orchestrate-evaluator` (community, unofficial) runs a rubric-based self-evaluation and can fetch the month's public starter. Use it only if the participant installs it; treat its output as another estimate.

## Exit gate

| Check | Proof |
|---|---|
| Every check has evidence or is UNKNOWN | the table in STATUS.md |
| Weakest sub-dimension named | STATUS.md |
| One fix chosen with time cost and proving gate | STATUS.md; participant agreed |
