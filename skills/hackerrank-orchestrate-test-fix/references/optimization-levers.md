# Optimization levers: what to change, by error pattern

Start from the evidence, not from a favourite technique. Run `score_sample.py --split runs/split.json --part tune --wrong-out runs/wrong.csv`, group the wrong rows by confusion pair, and read 3–5 of them in full (input, tool trace, observation, fired rule). Name the pattern below, then try its levers in order. Each lever becomes one queue item and one `experiment.py` (Class A) or `prompt_ab.py` (Class B) run.

Columns: **Why** it helps · **Cost** (clock and money) · **Class** A (code, re-grade from cache, free) or B (model, live runs, paid) · **Measure** (the script that proves it) · **Risk** · **When NOT to use it**.

Study tune rows only. Check rows are for scoring, never for reading. Few-shot or contrastive examples must be written for the domain, never copied from sample rows: `coupling_scan.py` treats copied sample text as coupling.

## 1. Right evidence, wrong decision

The trace shows the agent opened the right record and the observation is correct, but the label is wrong. Almost always Class A.

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Fix the rule in the rule table | the decision logic is wrong for a whole case | 10–20 min, free | A | `experiment.py` from cache | breaks rows the old rule got right (watch BROKE) | when the observation itself is wrong (that is pattern 2) |
| Rule precedence | two rules fire; the wrong one wins | 10 min, free | A | `experiment.py`, `rerun_diff.py` BROKE list | reorders other cases | when only one rule fires on the wrong rows |
| Add a missing field to a rule's `reads` | the rule cannot see the fact it needs | 15 min, free | A | `experiment.py` | widening `reads` can let untrusted text in; rerun `adversarial_rows.py` | when the field is free text (type it first) |
| Boundary definitions (`<` vs `<=`, cutoff time zone, inclusive dates) | off-by-one at a threshold flips a class | 10 min, free | A | `experiment.py` with `--ceiling-rows` | fixing one boundary can move many eval rows (check blast radius) | when the constant has SPEC provenance you would be overriding |

## 2. Wrong or missing evidence

The trace shows the agent never opened the record that decides the row, or opened the wrong one.

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Tool description and parameter names | the model picks tools and arguments from their descriptions | 15 min + live runs | B | `prompt_ab.py` | changes call patterns on every row | when the tool already returns the record and the model ignores it |
| Search query construction (normalise ids, try aliases) | exact-match search misses variants | 20 min, free if the query is built in code | A | `experiment.py` | wider matches pull in wrong records | when misses come from data that is truly absent |
| Retrieval depth / top-k | the right hit ranks just below the cut | 5 min, small token cost | A or B | `experiment.py` (cache) or `prompt_ab.py` | more context, more distraction | when the hit is not in the index at all |
| A rerank step (deterministic: exact id match first) | surfaces the decisive record | 30 min | A | `experiment.py` | one more component to defend | before simpler query fixes were tried |
| "No match returns an empty list" | an error or a fabricated stub reads as evidence | 10 min | A | `experiment.py`, `adversarial_rows.py` | none worth naming | when the tool already returns `[]` |
| Raise a tool-call cap that is too low | trace ends at the cap before the decisive call | 2 min, more tokens | B | `prompt_ab.py` (cost line) | cost and latency rise on every row | when traces stop well under the cap |

## 3. Model ignores the schema or invents labels

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Strict structured output: enums, `additionalProperties: false` | invalid values become impossible | 20 min | A | `experiment.py`, `preflight.py` enums | provider quirks (see `model-adapters.md`) | when the provider cannot enforce it: validate instead |
| Validate → retry once with the error message → fallback row | turns a bad answer into a fixed or an honest row | 20 min | A | `experiment.py` with `--fixes-defect` | retries cost tokens | never skip; it is a robustness requirement |

## 4. Confusion between two labels

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Written class definitions plus 2–3 contrastive BAD/GOOD examples in the prompt (synthetic, not sample rows) | the model learns the boundary, not a number | 30 min + live runs | B | `prompt_ab.py`, then `coupling_scan.py` | examples overfit if they echo the sample | instead of fixing a code rule that decides the label (pattern 1) |
| Move the boundary into a typed observation + rule | code decides, the model only reports the fact | 30–45 min | A | `experiment.py` | needs a new observation field | when the distinction cannot be stated as a fact |

Do not tune a numeric threshold until two labels separate on tune: that is the fastest way to overfit.

## 5. Unstable rows (flip between runs)

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Self-consistency only on rows flagged uncertain: k samples, majority vote, ties escalate | removes noise where it lives | k× tokens on flagged rows | B | `prompt_ab.py` (cost vs gain), `noise_floor.py` live | cost; ties escalate more rows | when the live noise floor is already 0, or on every row |
| Lower temperature or fix the seed where the provider allows | less sampling noise | 2 min | B | `noise_floor.py --mode live` | some models have no temperature control | when the model ignores it (see `model-adapters.md`) |

## 6. Over- or under-escalation

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Measure the escalation rate vs the sample's, then calibrate the gate's escalation conditions on tune and verify on check | escalation is scored like any label | 20 min | A | `score_sample.py --split runs/split.json --part check`, `experiment.py` | shifting the rate moves many eval rows | never "escalate everything": the participant reports this strategy was ruled invalid, and it loses every non-escalation row |

## 7. Hard rows only

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Model tiering: cheap model first, a stronger model when the gate or router flags difficulty | pays for strength only where it changes answers | 45 min + live runs | B | `prompt_ab.py` with `--est-cost-per-row` and `--max-cost` | the router itself can misroute | when the strong model does not beat the cheap one on the hard rows (measure first) |

## 8. Injected or garbled input obeyed

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Fence untrusted content as data with a nonce | the model reads it as content, not instructions | 15 min | B | `adversarial_rows.py` + `experiment.py` with `--fixes-defect` | none worth naming | never skip |
| Isolate rule `reads` from free text | injected text cannot reach a rule that does not read it | 20 min | A | `adversarial_rows.py`, `experiment.py` | none | never skip |
| Keep the adversarial file as a regression test | a later change cannot silently re-open the hole | 10 min | A | `adversarial_rows.py`, `preflight.py` | none | never skip |

## 9. Correct label, weak justification

Correct labels with weak or contradictory justifications were capped near 70 on the CSV score.

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Justification template filled from the evidence ids and the rules that fired (code composes, the model only phrases) | cannot contradict the label; always cites | 30 min | A | `preflight.py` justification check, `experiment.py` with `--field` on the label (0 label changes) | stiff wording | when justifications are already specific and varied |
| Checker: drop or flag any cited id the agent never opened this run | a citation counts only if it was opened | 20 min | A | `experiment.py`, `preflight.py` | none | never skip |

## 10. Label distribution collapse on eval rows

| Lever | Why | Cost | Class | Measure | Risk | When NOT |
|---|---|---|---|---|---|---|
| Compare eval vs sample label shares every run; flag any label whose share moves more than 15 points (JUDGEMENT; record it in CONSTANTS.md) | a change that looks fine on 32 rows can collapse 500 | 10 min | A | `profile_data.py --labels`, `experiment.py` blast radius on eval | the eval set may truly differ from the sample | as a target: never tune to match the sample share |

## Hypothesis queue (top of `docs/experiments.md`)

```
## Queue (approved by <participant> at <HH:MM>: "<their reason>")
| id | pattern | lever | rows targeted (ceiling) | class | est. cost | status |
|---|---|---|---|---|---|---|
| E7 | 1 right evidence, wrong decision | rule precedence | R07 R12 R19 (3) | A | 10 min, $0 | approved |
| E8 | 4 confusion refund/escalate | contrastive examples | R03 R22 (2) | B | 30 min, ~$0.40 | approved |
| E9 | 9 weak justification | template from fired rules | 11 rows | A | 30 min, $0 | dropped: ceiling < floor |
```
Status values: proposed → approved → running → KEEP / REVERT / dropped (with the reason). A row whose ceiling is under the noise floor of its part is dropped before it costs anything.
