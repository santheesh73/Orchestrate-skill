# Contract extraction

The output contract decides whether a row can score at all. Extract it literally, before design.

## Where to look, in order

1. `problem_statement.md` — output section, "exact columns", allowed values, serialization examples.
2. `AGENTS.md` — logging, required files, submission checklist (often at the end).
3. `README.md` — repo layout, where `output.csv` must be written, submission artifacts.
4. Sample labels (`sample_output.csv` or labelled columns) — the de facto serialization: separators, list order, casing, empty-cell form.
5. Extra instruction files (e.g. October's `agent_trace_instructions.md`).
6. The live challenge page — wins over everything.

`python scripts/profile_data.py --starter .` greps these for "must", "exact", "columns", "allowed", "required", `log.txt`, `tool=`, `model=` and prints file:line hints.

## `docs/CONTRACT.md` layout

~~~markdown
# CONTRACT (edition: <month> 2026, read <date>)

## Output
- File: output.csv at <path>. One row per id in <input file>; id column `<id>`.
- Columns, in order: `a`, `b`, `c`   (source: problem_statement.md:<line>)
- `b` allowed values: x | y | z       (source: …)
- Serialization: lists joined with `;` in <order>; empty = "" ; casing as in sample_output.csv
- Justification column: `c` — must cite evidence (source: …)

## Required files
- code.zip containing … ; README with run command ; evaluation/… (source: …)

## Log
- Path: <path>   Fields per entry: tool, model   Expected: tool=Claude Code, model=<exact id>

## Agent behaviour rules (from AGENTS.md, besides logging)
- <e.g. greet with the exact welcome text; give the exact submission URL when asked>

## Assumptions (each to confirm)
- ASSUMPTION: rows absent from <file> are out of scope — because …; confirm by …

## Machine-readable
```json contract
{"output": "output.csv", "inputs": "dataset/eval.csv", "id_column": "id",
 "columns": ["id", "decision", "reason"], "enums": {"decision": ["x", "y", "z"]},
 "nonempty": ["decision"], "justification_column": "reason",
 "sorted_by_id": "natural", "json_columns": {},
 "log_path": "log.txt", "log_fields": ["tool", "model"], "log_expect": {"tool": "Claude Code"}}
```
~~~

Every line cites its source (file:line). An unsourced rule is an assumption and is labelled as one.

## Traps seen in past editions

- **Files disagree on paths.** October's README put the reports at `code/evaluation/…`; its problem statement said `evaluation/…` inside code.zip. Record both, pick one as an assumption, and confirm on the live page.
- **"Sorted by id" with mixed-width ids** (`case_99`, `case_100`): string order and numeric order differ. Check the input file's own order; set `"sorted_by_id": "natural"` or `"lexical"` in the contract block so `preflight.py` checks the right one.
- **Template location ≠ submission location.** October's blank template was `dataset/output.csv`; the submission had to be at the repo root.
- **Serialization the starter states** (December: compact single-line JSON, LF line endings). Add `"json_compact": true` and `"line_endings": "LF"` so `preflight.py` checks them; `null` for pending and `0` for measured zero stay in your writer's tests.
- **JSON inside a cell** (October's `steps_json`). Add `"json_columns": {"steps_json": "array"}` so `preflight.py` checks it parses; the inner rules (fields, allowed pairs, ordering) belong in your own writer's validator and tests.
- **Enum values absent from the samples** (October: `NOT_APPLICABLE` appeared in 0 of 32 samples). `profile_data.py --allowed` lists them; design for them anyway.
- **Behaviour rules outside the output section** (welcome text, submission URL, time remaining). Put them in CONTRACT.md.

- The template `output.csv` header is the contract; a README example may lag it.
- Enum spelling and case differ between prose and samples: trust the samples for serialization, the prose for meaning, and record any conflict as an assumption.
- Required extra files (`evaluation/usage_report.md`, trace ZIP) are easy to miss because they are not in the output section.
- The log path is not always `$HOME`: Sep/Oct put it at the repo root.
- `escalate everything` / `reply to everything` were invalid strategies (May post-mortem): the contract implies a real decision per row.
