# Problem archetypes

Pick the closest shape, show the participant the top two, recommend one, and let them choose. Every archetype uses the same skeleton (build `architecture.md`): read-only tools → model loop → `submit_*` → deterministic engine → gate → writer. What changes is the tool set and the **decision seam**: the line between what the model observes and what code decides.

| Archetype | Seen in | Tell-tale signs | Suggested tools (read-only) | Model observes (submit schema) | Code decides |
|---|---|---|---|---|---|
| **Triage / route** | May (support triage), Aug (notification router) | messages or tickets, a corpus or user profile, labels like reply/escalate or now/batch/mute | `search_corpus(query, k)`, `read_doc(doc_id)`, `get_user_profile(user_id)` | intent enum, risk flags (booleans), matched doc ids actually opened, sender-trust enum | route label from a precedence table; escalate when evidence is missing or a risk flag is set |
| **Verify / audit** | Oct (deletion audit) | claims of "done", many systems/records, "prove it" | `get_request(id)`, `search_records(identifier)`, `read_record(record_id)`, `read_policy(category)` | identifiers found, per-system state observations with record ids and timestamps | complete/incomplete from state-at-cutoff rules; ordered remediation from a policy table |
| **Decide / recommend** | Sep (Buy or Wait) | numeric profiles, dated events, a choice among plans | `get_profile(user_id)`, `list_events(user_id, window)`, `read_messages(user_id)` | extracted commitments, income confirmations, stated preferences (typed, with message ids) | all arithmetic and the recommendation from a rule table with tie-break order |
| **Extract / plan** | (generic) | unstructured input → structured fields or ordered steps | `read_input(id)`, `lookup_reference(key)` | extracted fields with source spans | normalisation, validation, ordering, step generation |
| **Multimodal review** | Jun (damage claims), Aug (posters, voice) | images/audio per row, "not enough information" class | `inspect_image(image_id, question)`, `lookup_requirement(object_type)` | per-image observations (visible / not visible / contradicts), quality flags | verdict from requirement coverage; insufficient evidence → the safe class |
| **Allocate / plan under constraints** | Dec (campaign budgets) | a budget, a primary goal and a limit on a second metric, dated evidence, a cutoff date, SQLite reports, images or video | `get_brief(campaign_id)`, `query_delivery(scope_id, as_of)`, `get_outcomes(ad_id, as_of)`, `get_ab_test(test_id)`, `inspect_creative(ad_id, timestamp)` | the evidence used, per-ad claims, a proposed allocation and test design | the `as_of` filter (in the tools), metric arithmetic, budget and spend-limit sums, eligibility, the secondary-limit check, `unallocated_budget_usd`, leaving unsupported spend unallocated |

## How to choose

- Which outputs are **computable** from typed facts? Those belong to code.
- Which inputs are **unstructured or perceptual**? Those are what the model reads through tools.
- Where can an attacker put text? That text may only reach the model, never the rules.
- If nothing fits, say so and combine two rows; do not force a shape.

## Common losses per archetype

- Triage: citing a document the agent never opened; escalating everything (invalid).
- Verify: comparing the wrong timestamp; missing historical identifiers.
- Decide: letting the model do arithmetic; ties broken differently from the spec.
- Extract: serialization drift (separators, order).
- Multimodal: claiming a detail that is not visible; no blank-image control.
