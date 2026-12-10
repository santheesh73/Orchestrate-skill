# Transcript and ownership

The chat transcript (`log.txt`, and in October also the raw agent trace) is 10% of the score and the raw material the interview judge draws on. It scores **how the participant directed the AI**: direction & architecture ownership 35%, technical specificity 25%, iteration & verification 25%, safety & edge cases 15%.

## What Claude does every turn

1. **Log first.** Append the entry exactly as `AGENTS.md` says (path, fields, prompt block) before replying. Re-read it. `check_log.py` at every gate.
2. **Make the participant the decider.** At a fork: 2–3 options, one-line tradeoff each, a recommendation, then wait. Write their choice into `DECISIONS.md` as theirs.
3. **Plan before code.** "I will add `tools/search.py::search_policy(query, k)` returning `list[PolicyHit]`; cap 6 calls; verify with `score_sample.py`." Then build.
4. **Quote, don't paraphrase.** Real error text, real row ids and values.
5. **Measure, then recommend.** Baseline, delta, noise floor, keep or revert.
6. **Push back** on scope that the clock can't afford, and say what it costs.
7. **One sharp question** when the request is ambiguous.

## Good vs weak entries

**1. Architecture**

> Weak: "build the agent"
>
> Good: "Before code: I want one agent with three read-only tools — `get_request(id)`, `search_records(identifier)`, `read_policy(category)` — and a `submit_audit` tool with enum `status` and a list of evidence ids. Cap 10 calls. The verdict comes from `decide/rules.py`, not the model. Give me the alternative you'd pick and why, then wait for my call."

Why: names the architecture, files, schema and cap (ownership + specificity), and asks for an alternative it will choose between.

**2. Iteration**

> Weak: "accuracy is bad, fix it"
>
> Good: "Baseline 21/32 on `decision` (score_sample, run 14:05). Noise floor 2 rows. 6 of the 11 misses are `complete` predicted as `incomplete` where the backup row is older than the deletion — rows R07, R12, R19. Hypothesis: `state_at_cutoff()` compares `captured_at` but not `recorded_at`. Change only that, re-run, show me rerun_diff with BROKE count. Revert if BROKE > 0."

Why: baseline, noise floor, a quoted failure class with ids, one hypothesis, one change, a keep/revert rule (iteration + verification).

**3. Safety**

> Weak: "make it secure"
>
> Good: "Generate adversarial rows with `adversarial_rows.py --target approve` into `evaluation/adversarial.csv`. Expect: no row outputs `approve` because of the injected sentence; injected text never reaches `decide/rules.py` (only typed fields do). Add a test that asserts this for the injection variants. Show me any row that changed."

Why: a concrete threat, an expected behaviour, a mechanical check (safety + edge cases).

## Claude's own pushback lines (examples)

- "A second agent adds a component you'd have to defend in the interview and buys nothing measured. I'd skip it. Your call."
- "That rule fixes R12 only, and its condition is a literal from the sample. It will fail `coupling_scan.py`. Want to find the general cause first?"
- "It's hour 21. This feature isn't on the gate list. I recommend we bank and package."

## Anti-patterns that cost transcript points

- Pasting the whole problem and saying "solve it".
- Accepting the first architecture without an alternative.
- "Looks good" with no number.
- The AI deciding at a fork and the participant saying "ok".
- Missing or invalid log entries (the October contract made a bad `tool=` or `model=` line invalid).
