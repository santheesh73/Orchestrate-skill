# DESIGN — <edition / problem name>

Status: DRAFT | AGREED (by <participant>, <time>)   ·   Time-box: hours 1–3

## 1. Problem in one paragraph
<what goes in, what must come out, what "correct" means>

## 2. Output field map
| Output column | Source | Module | Notes |
|---|---|---|---|
| `status` | rule R1–R6 over Observation | `decide/engine.py` | enum from schema.py |

## 3. Tools (2–4, read-only)
| Tool | Input | Returns | Empty means |
|---|---|---|---|
| `search_records` | identifier | records with ids | no record in the systems searched |

## 4. Agent loop
- Function: `agent/loop.py::run_agent(row) -> Observation`
- Call cap: `MAX_TOOL_CALLS = 8` (BOUND) · budget per row: <tokens/$> · forced tool use: yes
- Final answer: `submit_<x>` (schema in `agent/schema.py`)

## 5. Submit schema
| Field | Type | Allowed | Read by rules? |
|---|---|---|---|
| `evidence_ids` | list[str] | ids returned this run | yes (gate checks) |

## 6. Rule table (ordered, first match wins)
| Id | When | Then | reads |
|---|---|---|---|
| R1_invalid_input | row failed validation | escalate | {valid} |

## 7. Gate
<agree / repair / reject policy; what the model may decide; what code overrides>

## 8. Failure handling
| Failure | Detected at | Disposition |
|---|---|---|
| model returns invalid submit twice | gate | fallback row, reason logged |

## 9. Cache, determinism, cost
Key `sha256(input + PROMPT_VERSION + model)` · `--from-cache` · budget stop `MAX_COST_USD` · boundary: deterministic given the cache.

## 10. Threat model
<which inputs an attacker controls; which functions may see them>

## 11. Evaluation plan
Sample scoring (`score_sample.py`), noise floor (`noise_floor.py`), adversarial file, keep/revert rule.

## 12. Open questions (deferred, with how they'll be measured)
