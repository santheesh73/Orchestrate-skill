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

## Assumptions (each to confirm)
- ASSUMPTION: rows absent from <file> are out of scope — because …; confirm by …

## Machine-readable
```json contract
{"output": "output.csv", "inputs": "dataset/eval.csv", "id_column": "id",
 "columns": ["id", "decision", "reason"], "enums": {"decision": ["x", "y", "z"]},
 "nonempty": ["decision"], "justification_column": "reason",
 "log_path": "log.txt", "log_fields": ["tool", "model"], "log_expect": {"tool": "Claude Code"}}
```
~~~

Every line cites its source (file:line). An unsourced rule is an assumption and is labelled as one.

## Traps seen in past editions

- The template `output.csv` header is the contract; a README example may lag it.
- Enum spelling and case differ between prose and samples: trust the samples for serialization, the prose for meaning, and record any conflict as an assumption.
- Required extra files (`evaluation/usage_report.md`, trace ZIP) are easy to miss because they are not in the output section.
- The log path is not always `$HOME`: Sep/Oct put it at the repo root.
- `escalate everything` / `reply to everything` were invalid strategies (May post-mortem): the contract implies a real decision per row.
