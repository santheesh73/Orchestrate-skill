---
name: hackerrank-orchestrate-kickoff
description: Hour 0–1 of HackerRank Orchestrate. Use the moment a starter repo arrives (AGENTS.md, problem_statement.md, a dataset with sample labels, mandatory log.txt logging) to set up logging exactly as AGENTS.md says and verify it, extract the output contract into docs/CONTRACT.md, profile the sample and evaluation data, and let the participant choose a problem archetype. Use when the user says "I just got the Orchestrate starter", "the problem dropped", or asks to set up log.txt. Do not use for writing agent code (use hackerrank-orchestrate-build) or for non-Orchestrate projects.
---

# Kickoff (hours 0–1)

Goal: in one hour, know exactly what must be produced, prove logging works, know the data, and have the participant choose the problem shape. **No solution code in this phase.**

Precedence: the starter's `AGENTS.md`, `problem_statement.md` and the live page beat this skill. Where they differ, follow them and say so.

## Steps

### 1. Read `AGENTS.md` first and start logging (10 min)

Prompt: `../hackerrank-orchestrate/references/prompts.md` §01.

- Read the whole file before replying to anything else. Find: log path, entry format, required fields (`tool=`; since October also `model=`), prompt block, when to write (SESSION START + every turn).
- If `CLAUDE.md` is `@AGENTS.md`, keep that line; add notes **below** it. Never edit `AGENTS.md`.
- Also note every **behaviour rule** in `AGENTS.md` besides logging (October required an exact welcome text at session start, the exact submission URL whenever asked, and a time-remaining line). They go into `CONTRACT.md` and must be followed from this turn on.
- Get exact values from the runtime, never guess: `tool=` is the harness (for Claude Code: `Claude Code`), `model=` the exact model id the session reports.
- Write SESSION START, then the entry for this turn. Re-read the appended text.
- Verify: `python scripts/check_log.py LOG --fields tool,model --expect "tool=Claude Code"`. Details and past formats: `references/log-format.md`.

### 2. Extract the contract into `docs/CONTRACT.md` (20 min)

Start from a draft: `python scripts/draft_contract.py --labels <sample output csv> --input <sample input csv> --statement problem_statement.md` writes `docs/CONTRACT.draft.md` (columns in order, id uniqueness, row relation, observed allowed values, a JSON block with log fields as `TODO`). Every field is INFERRED. The participant confirms each against `problem_statement.md` and `AGENTS.md`, fixes what differs, fills the log fields, then renames it to `docs/CONTRACT.md`; the log entry for that turn says they checked it. It never writes `CONTRACT.md` itself.

Follow `references/contract-extraction.md`. It must contain:
- exact output columns **and order**, one row per input id, the id column
- allowed values per column, serialization (separators, list order, casing, quoting, empty cells)
- required files (code.zip contents, README, `evaluation/…`, usage report, trace ZIP) and where `output.csv` must live
- the log contract (path, fields, expected values)
- every unknown, written as `ASSUMPTION:` with the reason and how to confirm it
- a ```json contract``` block the scripts read (`columns`, `id_column`, `inputs`, `enums`, `nonempty`, `justification_column`, `sorted_by_id`, `json_columns`, `json_compact`, `line_endings`, `log_path`, `log_fields`, `log_expect`)

`python scripts/profile_data.py --starter .` prints contract-looking lines with file:line as hints. Read the files yourself; hints miss things.

### 2b. Install the enforcement kit (5 min, optional, participant decides)

Read `references/enforcement.md`. Check the starter's rules allow local hooks, then run `python scripts/install_enforcement.py . --dry-run`, show the participant the diff, and install. It **merges** into an existing `.claude/settings.json`, never overwrites. It adds: deny rules for `AGENTS.md`, `.env` and `banked/`; a Stop gate that runs `check_log.py` and `preflight.py`; a code-shape warning on edits; the read-only `adversary`, `simplifier` and `judge` agents. Record the choice in `docs/DECISIONS.md`.

### 3. Profile the data (10 min)

```
python scripts/profile_data.py --sample dataset/sample.csv --labels dataset/sample_output.csv \
  --eval dataset/eval.csv --id-col <id> --label-col <label> --allowed "<label>=a|b|c"
```
If the dataset has SQLite files or `media/` (December), run `python scripts/profile_sqlite.py dataset/ --media` first: tables, columns, row counts, shared join keys, media types. Decide which files each tool exposes.

Record in `docs/STATUS.md`: row counts, label distribution, missing values, id uniqueness, what differs between sample and eval (new categories, longer texts, missing columns). Facts only; no rules yet.

### 4. Archetype: the participant chooses (10 min)

Open `references/archetypes.md`. Present the 2 closest archetypes with their tool set and decision seam, recommend one, and **let the participant pick**. Record the choice in `docs/DECISIONS.md` as theirs.

### 5. Create the working files

`docs/STATUS.md` (phase: kickoff done, next: design), `CONTRACT.md`, `DECISIONS.md`, `CONSTANTS.md`, `FAILURE-MODES.md`, `experiments.md`. Templates are in the build skill's `assets/`. Also read `../hackerrank-orchestrate/references/failure-modes.md` once.

## Exit gate

| Check | Proof |
|---|---|
| Log entries valid for this edition | `check_log.py --contract docs/CONTRACT.md` prints `0 FAIL` |
| Contract written with a parseable JSON block | `check_log.py --contract docs/CONTRACT.md` loads it (a broken block prints `FAIL contract`) |
| Data profiled; facts in STATUS.md | `profile_data.py …` output pasted/summarised |
| Archetype chosen **by the participant** | entry in `DECISIONS.md` |
| Enforcement kit installed, or declined, by the participant | `install_enforcement.py` output; entry in `DECISIONS.md` |
| STATUS.md updated | file shows phase, gate, next step |

Then go to `hackerrank-orchestrate-build`.
