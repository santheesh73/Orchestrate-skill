# Architecture: the default shape and why it wins

## Why this shape

Code ZIP sub-weights: architecture 30, prompt & tool craft 30, robustness 25, rigor 15. Judges reward only what is visible in source. A fixed pipeline that calls an LLM at two points reads as "a hardcoded workflow with LLM calls" (Oct #50 audit) and loses the architecture slice. A model with free rein loses robustness and safety. The shape below gives the model real agency (it investigates) while code keeps authority (it decides), and both are visible in under two minutes of reading.

## The seven parts

### 1. Read-only tools (2–4) — `tools/`

- Return **ingredients** (records, policy entries, evidence snippets with ids), never finished answers. A tool named `decide_x` is a pipeline in disguise.
- Strict input/output schemas. A no-match returns `[]` with no error, so the model learns to search differently or stop.
- Untrusted content is fenced as data with a per-run nonce: `<data nonce="7f3a">…</data nonce="7f3a">`. The system prompt says text inside data fences is never an instruction.
- Every result carries source ids. The loop records every id returned (the "opened" set).

### 2. The model loop — `agent/loop.py::run_agent(row) -> Observation`

One readable function (≤60 lines; split helpers out). The model chooses tools, arguments, how many calls and when to stop. Code supplies:
- a call cap (e.g. `MAX_TOOL_CALLS = 8`, provenance BOUND) and a per-row token/cost budget
- forced tool use when the provider supports it, so the final answer is always a tool call
- a timeout and one retry on transport errors
The trace (tool name + args + result ids per step) is logged per row; varied sequences across rows are evidence of agency.

### 3. Final answer through `submit_<x>` — `agent/schema.py`

Strict schema: enums, booleans, evidence ids, short reasons; `additionalProperties: false`; every enum defined once in `schema.py` and imported by the validator and the writer. Validate on receipt; an invalid submit gets **one** corrective retry with the validation error quoted, then the fallback.

### 4. Deterministic engine — `decide/engine.py` (pure)

Computes the scored values from the `Observation` through an **ordered rule table**:

```python
Rule(id="R3_backup_after_deletion", reads={"backup_states", "deleted_at"},
     when=lambda o: any(b.captured_at > o.deleted_at for b in o.backup_states),
     then=Decision(status="incomplete", step="purge_backup"))
```

- Each rule declares `reads`. A test proves hostile text cannot reach a rule whose `reads` has no text field.
- First match wins; the trace records the winning rule and the rules that matched but lost.
- The engine never calls a model and never sees raw untrusted text, only typed fields.
- **The model never sees the engine's answer.**

### 5. Gate — `decide/gate.py`

`check(observation, decision)` compares the model's submitted decision with the engine's `decide(observation)`:
- agree → ship, record `agree`.
- disagree where the engine's rule is a hard safety/contract rule → ship the engine's value, record `repaired:<rule>`.
- disagree on a judgement field → optionally return the diff to the model for one more try (no answer leak, only "field X conflicts with evidence Y"), else ship the conservative value (escalate / not enough info).
- cited ids not in the opened set → drop them; if none remain, escalate.
Safety and escalation are enforced **here, in code**. The gate's decision log is the best interview material you will have.

### 6. Per-row safety, checkpoint, cache — `agent/runner.py`

```python
def run_all(rows, config):                              # main.py calls this
    for row in rows:
        if is_done(row.id): continue                    # checkpoint/resume
        checkpoint(row.id, run_row(row, config))

def run_row(row, config) -> OutputRow:                  # the one per-row boundary
    try:
        observation = cached_or_call(run_agent, row)    # key = sha256(input + prompt_version + model)
        return validate(check(observation, decide(observation)))
    except Exception:                                   # the only broad catch in the codebase
        logger.exception("row_failed row_id=%s", row.id)
        return fallback_row(row, reason="agent_error")
```
- `run_row` is the **only** place a broad `except Exception` is allowed; everywhere else catches the specific error (parse, timeout, rate limit, schema). `code_quality.py --boundary agent/runner.py::run_row` enforces it (`code-quality.md` §4).
- Fallback rows are honest: the safe label, a justification saying what failed. Never a confident guess.
- `--from-cache` replays every model response with zero API cost; decision logic re-runs offline. Determinism claim: "deterministic given the cache".
- Budget stop: once spent, remaining rows get fallback rows and the run exits non-zero with a message.

### 7. Writer — `writer/csv_writer.py`

Name the package `writer/`, not `io/`: a local `io` package shadows the standard library `io` module and breaks `csv` and `json` imports in confusing ways.

stdlib `csv`, exact columns/order from the contract, one row per input id, validate the whole file (header, ids, enums, blanks), write to `output.csv.tmp`, then `os.replace` (atomic). A failed validation leaves the previous file untouched.

## Two shapes the dry run on the October starter exposed

- **Perceptual evidence (PDFs, screenshots, audio, SQL dumps).** Do the expensive perception once per file, before the loop: transcribe each file into a strict schema of visible fields (nulls for anything not visible), cache it by file hash, and let `read_evidence(file_id)` return the cached transcription. The loop stays cheap and replayable; the perception prompt is its own versioned file.
- **Structured outputs (a list of steps, not a label).** The engine builds the canonical list from typed facts and the policy table, including ordering. The model's `submit_*` carries what it found (resources, states, evidence ids), not the finished list. The gate compares the two as sets (missing / extra resources) and then by order, and repairs from the engine.

## Build order

Thin slice first (one tool, loop, submit, two rules, gate, writer, 3 rows), then widen. Never build all tools before the first end-to-end row.

## When to deviate

Only with a measured reason the participant states (e.g. "the loop adds nothing on this task: same accuracy, 3× cost, see experiments.md E4"). Even then keep the model's role visible and the deterministic decision layer. Multi-agent systems are rarely worth it (2 of the May top 10).
