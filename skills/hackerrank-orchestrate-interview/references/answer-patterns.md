# Answer patterns

## The four-beat answer

1. **Direct answer** (one sentence).
2. **One concrete detail:** a file and function, a number with its run, or a row id.
3. **Tradeoff:** what you gave up or the alternative you rejected, and why.
4. **Limitation:** where it stops working or what you did not test.

Aim for 4–6 sentences per answer. Stop after the limitation.

### Example

Q: "Where is the model called and what can it decide?"

> Weak: "The model does the reasoning and then we post-process its output."
>
> Good: "The model is called only inside `run_agent` in `agent/loop.py`: it chooses which of three read-only tools to call, up to eight calls, and then submits typed observations through `submit_audit`. It cannot decide the final status — `decide/engine.py` computes that from the observations with an ordered rule table, and `decide/gate.py` compares the two. I chose that over letting the model label directly because on the samples the model-only version flipped 4 of 30 rows between runs, versus 0 for the engine replayed from cache. The limitation is that if the model misses a record during investigation, the engine can't recover it — that's where most of my remaining errors are, about 5 rows on the samples."

## Phrases that score

- "I chose X over Y because <measured reason>."
- "That value is a bound, not tuned: it caps cost; I never swept it."
- "Deterministic given the cached model records; fresh calls flip about 2 of 30 rows."
- "I didn't test that. The closest evidence I have is…"
- "The AI proposed A; I rejected it because…"

## Never claim

| Don't say | Say instead |
|---|---|
| "chosen after evaluation" (for an unswept value) | "a judgement call / a bound; here's why it's reasonable" |
| "it's deterministic" | "deterministic given the cache; fresh calls vary by N/M rows (measured)" |
| "it's robust to injection" (untested) | "injected text can't reach rules that don't read text — tested in `test_gate.py`; the model itself can still be fooled in its observations" |
| "accuracy is 90%" | "26/32 on the samples (MEASURED); the hidden set is larger, I can't know that number" |
| "the AI wrote that part" (as the whole answer) | "Claude drafted it from my spec; I checked it by…" |
| internal codes ("R6 fires before C0") | the domain words ("the late-backup rule runs before the identity check because…") |
| "no limitations" | the two biggest, with rows affected |
