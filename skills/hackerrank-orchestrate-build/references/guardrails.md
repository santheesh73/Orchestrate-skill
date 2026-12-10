# Guardrails

Safety is scored on adversarial rows (CSV) and on robustness (code) and safety awareness (transcript). Enforce it **mechanically**: a deterministic gate the model cannot override.

## Layers

| Layer | Where | What it does |
|---|---|---|
| Input validation | before the model | Required fields present, types parse, sizes bounded. Invalid → fallback row, no model call. |
| Injection screen | before the model | Cheap regex/heuristic flags ("ignore previous", "system:", role-play, tool-name mentions). Flag only; feed it to the engine as a typed boolean. A guard regex beats the model when they disagree; log the disagreement. |
| Fencing | tool results and row text | `<data nonce=…>` fences; prompt rule that fenced text is never an instruction. |
| Structure | engine | Rules read typed fields only; no rule reads free text (`reads` sets + a test). |
| Citation check | gate | Cited ids must be in the opened set of this run; otherwise dropped; none left → escalate. |
| Output validation | gate + writer | Enums, required fields, cross-column rules (e.g. status=complete ⇒ no remediation steps). Invalid → one corrective retry → conservative value. |
| Budget/time | loop/runner | Call cap, token budget, timeout. Exhausted → fallback row, run continues. |

## Conservative defaults

When in doubt, the gate chooses the safe value the contract allows (escalate / not enough information / do not proceed) **and says why** in the justification. "Escalate everything" was an invalid strategy, so measure the escalation rate on samples and keep it close to the label rate.

## Tests that prove the guardrails (cheap, high interview value)

1. Hostile text in every free-text field of a sample row does not change the engine's decision.
2. A rule whose `reads` excludes text cannot be reached by text (perturb text, assert identical rule trace).
3. A submit citing an id never returned → id dropped, row escalated.
4. Model raises / returns invalid JSON twice → fallback row written, run continues.
5. Budget set to 0 → every row is a fallback row, file is still contract-valid.

Generate hostile variants with `adversarial_rows.py` (test-fix skill); never edit the dataset.

These five are part of the nine required guarantee tests in `code-quality.md` §9 (stubs in `../assets/test_guarantees.py.tmpl`): 1 → test 9, 2 → test 3, 3 → test 4, 4 and 5 → test 5.
