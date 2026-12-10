# Winner patterns

What top finishers built, described in this skill's own words. No code or prose is copied; read the originals for detail (credits in the repo's `THIRD_PARTY_NOTICES.md`). Labels: VERIFIED = read in the repo on 2026-12-10; INFERRED = second-hand.

## The shape they converge on

```
read-only tools  ->  model loop (model picks calls, code caps them)  ->  submit_* tool (strict schema)
                                                                               |
deterministic engine computes its own answer from the same evidence  ->  gate: diff, repair or reject
                                                                               |
                                                     writer: exact columns, validated, atomic
```

Why it wins: it earns the **architecture** slice (there is a real agent), the **prompt & tool craft** slice (tools and schemas are the prompt), **robustness** (the gate and the per-row fallback are visible in source), **CSV safety** (injected text cannot reach rules that do not read text) and the **interview** ("where is the model called, what may it decide, what checks it?" has a one-sentence answer).

## Per source

| Source | Result | What to take |
|---|---|---|
| `saai-syvendra/hackerrank-orchestrate` | May #1 (VERIFIED) | One agent, one combined search/read/grep tool, at most ~8 calls per ticket. Injection screening runs **before** the model. A citation counts only if the agent actually opened that file in this run. A cheap model handles easy rows; a stronger one handles hard rows. Default under doubt: escalate. ~2.7k lines. |
| `srshriv/Multi-Modal_Evidence_Review_System-Orchestrate_Winner` | June #1 (VERIFIED) | Two narrow tools (`inspect_image`, `lookup_evidence_requirement`); the verdict is returned through a `submit_verdict` tool call, not free text. ~2.7k lines, no test suite: robust code paths mattered more than test count. |
| `swayam-mishra/hackerrank-orchestrate` | June #3, Aug #37 (VERIFIED) | "The model describes, plain code decides." A fixed-precedence rule table where every rule declares the fields it `reads`; tests prove injected text cannot reach a rule that reads no text. Model observations cached so decision logic re-runs offline for free. |
| `G26karthik/ghost-data-still-exists` | Oct #1 (INFERRED: repo not reachable on 2026-12-10; pattern from the orchestrate-loop teardown) | Read-only tools → loop with tool-use forced and a call cap → final plan via a strict `submit_*` tool → a deterministic engine computes its own plan privately → a gate diffs, returns the diff for up to two retries, then ships the engine's row. The model never sees the engine's answer. ~3.6k lines, one module per stage, no `utils`. A guard regex beats the model on disagreement, and the disagreement is logged. |
| `bsrikumar855-dot/Orchestrate-loop` (`kit/OCT-AUDIT.md`, `WINNERS-AUDIT.md`) | Oct #50 self-audit (VERIFIED) | Losses: no tool loop ("hardcoded workflow with LLM calls"), an 11.5k-line zip vs winners' 2.7–4.5k, functions of 120–368 lines, interview prep from a table of internal codes. The interview cost 6.4 points vs the top-10 average; the CSV was already top-10 level. |
| `Aswin-Times/hackerrank-orchestrate-skills` | skill pack (VERIFIED) | Master plan plus phase gates; a failure-routing table; small stdlib checker scripts. |
| `jash0803/hackerrank-orchestrate-evaluator` | evaluator (VERIFIED) | Self-evaluation against the four-signal rubric; pulls each month's public starter from `interviewstreet/hackerrank-orchestrate-<month>26`. Optional deeper judge for the selfscore phase. |
| `NITISH-R-G/hackerrank-orchestrate-skills` | skill pack (VERIFIED) | Change-record discipline, negative controls for every audit (a planted defect the check must catch), provenance labels on constants. |

## Patterns worth stealing, ranked by points per hour

1. **Final answer as a tool call** with enums, booleans, evidence ids and `additionalProperties: false`. One hour; lifts architecture, prompt craft and CSV validity.
2. **Gate between model and engine.** Records which rule fired and whether the model agreed. Lifts robustness, safety and the interview.
3. **Citation = opened this run.** Track tool-call ids; drop or escalate any cited id the trace never opened.
4. **Content-addressed cache** `sha256(input + prompt_version + model)` with `--from-cache`. Makes reruns free, determinism claimable, and the clean-room check possible.
5. **Rule table with `reads` sets** plus one test that hostile text cannot reach text-blind rules.
6. **Small code.** ~2.5–4.5k lines, functions ≤60 lines, analysis code out of the zip.
7. **Key numbers in Markdown prose** (README / evaluation report). Cheap insurance; the claim that the code judge ignores CSV/JSON is the Oct #1 author's and is unverified.
8. **Model tiering** (cheap for easy rows, strong for hard) only after the baseline is banked.

## What did not distinguish winners

- Multi-agent systems: 2 of the May top 10; single agent + tools was 7 of 10.
- Test counts: May #1 and June #1 shipped none. Tests help you, not the judge, unless they prove a guarantee you claim.
- Frameworks: none of the winners needed one.
