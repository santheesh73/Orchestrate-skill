# Justifications

Correct actions with weak or contradictory justifications were capped around 70 for that row (organizer post-mortem). On a 30-point signal that is real money.

No justification column? Then the evidence lives in fields such as `evidence_id` or a cited-source column. The same rules apply to those ids: opened this run, specific to the row, consistent with the decision.

## Rules

1. **Cite real evidence ids** that the agent opened this run (record ids, doc ids, image ids, message ids).
2. **Name the deciding fact** in the domain's words, and the rule it triggered.
3. **Show uncertainty** when the gate marked the row uncertain or repaired it.
4. **Explain escalations:** what was missing or conflicting, and what would resolve it.
5. **Never contradict the label.** Generate the text from the gate's final record, after the decision, never before.
6. **Row-specific.** Two rows with different evidence should not share a sentence.
7. **Short.** One to three sentences unless the contract asks for more. No boilerplate preamble.

## Good vs weak

| Weak | Good | Why |
|---|---|---|
| "Based on the analysis, the deletion is incomplete." | "Incomplete: backup B-2231 (captured 2026-09-02, after the 2026-08-30 deletion) still holds the user's old email; purge it from the nightly archive." | evidence id, dates, deciding fact, remediation |
| "The claim is supported." | "Supported: image IMG-3 shows a cracked rear bumper matching the claim; IMG-1 and IMG-2 are too dark to use." | per-image evidence, uncertainty shown |
| "Escalated for review." | "Escalated: the request cites order 88412, but no order record matches the account or its previous phone number; a human needs to confirm identity." | why, what's missing |
| "Pay in full. The user cannot afford it." | — | contradicts the label: never ship |

## How to produce them

- Template filled by code from the gate record: `{verdict}: {deciding_fact} ({evidence_ids}){uncertainty_clause}{next_step}`.
- Or a model call that receives the final decision + evidence and may only phrase it (validate: label words present, ids ⊆ opened set).
- `preflight.py --justification-col <col>` fails blank, short, generic, or one text reused on more than half the rows.

## Check by hand

Read 10 random justifications next to their rows before banking. Would a reviewer find the cited record from the id alone?
