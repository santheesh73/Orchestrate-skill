---
name: hackerrank-orchestrate-interview
description: Prepare for the 30-minute HackerRank Orchestrate AI judge voice interview (30% of the score) from the participant's own code, constants and measured runs. Generates grounded questions with interview_drill.py, runs a one-question-at-a-time mock interview that checks every answer against the code, rewrites weak answers, and drills the "trace one input through the system" walkthrough. Use from hour 14 onward in parallel with fixing, or when the user says "prep me for the AI judge", "mock interview", or "how do I explain my agent". Do not use for generic job interviews or to invent transcripts or results.
---

# Interview prep (from hour 14, in parallel)

The interview is 30% of the final score and the first tie-break. Sub-weights: **technical depth & ownership 40 · problem understanding & judgement 25 · communication clarity 20 · honesty & self-awareness 15.** In the Oct #50 audit it was the whole gap to the top 10 (−6.4 points) while the CSV was already top-10 level.

## Steps

Prompt: `../hackerrank-orchestrate/references/prompts.md` §10.

1. **Generate grounded questions.**
   ```
   python scripts/interview_drill.py <code dir> --constants docs/CONSTANTS.md \
     --worst runs/wrong.csv --out docs/interview-drill.md
   ```
   It lists constants missing from CONSTANTS.md, thresholds, orderings, model-call parameters and your worst sample rows, each with file:line.
2. **Close provenance gaps.** Every constant it lists gets a row in `CONSTANTS.md` (SPEC/MEASURED/STANDARD/BOUND/JUDGEMENT). Do not upgrade a BOUND or JUDGEMENT to MEASURED to sound better.
3. **Prepare the walkthrough** (`references/rehearsal.md` §Walkthrough): one real row, entry point → tools called → submit → rule fired → gate → written row, with real names and values. Two minutes, spoken.
4. **Prepare plain-language cards** for each topic in `references/judge-topics.md`, using the pattern in `references/answer-patterns.md`: direct answer → one concrete detail (file, number, row) → tradeoff → limitation. No internal codes out loud.
5. **Mock interview** (`references/rehearsal.md`): delegate to the read-only `judge` agent, which cannot read your notes and marks each answer verified/unsupported/wrong with file:line; its verdicts are proposals you decide on. Without the agent, Claude asks one question at a time, waits, checks the answer against the code and runs, then follows up on the gap. At least one full 30-minute mock. Record each question and the weakest answer in `docs/interview-notes.md`.
6. **Rewrite the weakest answer** and re-ask it.

## Honesty rules (kept from the practice skill; they protect the 15% honesty line and everything else)

1. Rehearse the submitted implementation, not a generic architecture.
2. Every claim must be checkable in code or a run file. Untested → say "untested".
3. Distinguish MEASURED values from SPEC constants and JUDGEMENT calls; volunteer uncertainty.
4. Never manufacture transcript history, timestamps, ownership or test results.
5. A fluent answer is not evidence; check it against the source.
6. Say "I decided" only for decisions in `DECISIONS.md` marked as the participant's; say "the AI proposed, I chose X because…" otherwise.

## Never claim (see `references/answer-patterns.md`)

"Chosen after evaluation" for an unswept value · "deterministic" without "given the cache" · robustness you did not test · accuracy on the hidden set · "the AI built it" as the answer to a design question · internal rule codes as explanations.

## Exit gate

| Check | Proof |
|---|---|
| Every constant covered with provenance | `interview_drill.py --constants` shows 0 missing constants |
| Walkthrough rehearsed on a real row | `docs/interview-notes.md` has the row id and the spoken trace |
| One full mock interview done | questions + scores per answer in `interview-notes.md` |
| Weakest answer rewritten and re-asked | before/after in `interview-notes.md` |
