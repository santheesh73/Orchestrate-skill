# Paste-ready prompt pack

Twelve prompts for the moments that matter, written in the participant's voice. `log.txt` records your prompts word for word, so each one shows ownership: it names files, functions, fields and thresholds, says how the result will be checked, and sets one constraint. Fill every `<placeholder>` before sending; a prompt sent with a placeholder still in it reads as copy-paste in the transcript. Edit the wording so it sounds like you.

Script paths are written as `<skills>/…`: the installed skills folder, usually `~/.claude/skills`. The three agents (`adversary`, `simplifier`, `judge`) exist once the kickoff skill's enforcement kit is installed.

## Placeholders

| Placeholder | Fill with | Where to find it |
|---|---|---|
| `<skills>` | installed skills folder | `~/.claude/skills` by default |
| `<log path>` | the log file `AGENTS.md` names | `AGENTS.md` (October: `log.txt` at repo root) |
| `<sample csv>` / `<labels csv>` / `<eval csv>` | the sample input, its labels, the evaluation input | `dataset/` in the starter |
| `<id col>` | the id column | `docs/CONTRACT.md` |
| `<label col>` / `<field>` | a scored output column | `docs/CONTRACT.md` columns |
| `<text col>` | the free-text input column attackers would write into | the sample CSV header |
| `<allowed values>` | allowed values of `<label col>`, separated by `\|` | `problem_statement.md` |
| `<tool names>` | the 2–4 read-only tools you chose | `docs/DESIGN.md` |
| `<submit fn>` | the final-answer tool, e.g. `submit_verdict` | `docs/DESIGN.md` |
| `<cap>` | max tool calls per row | `docs/CONSTANTS.md` |
| `<run cmd>` | the README's own run command | your README |
| `<N>` / `<M>` | measured numbers from the last run | `score_sample.py` / `noise_floor.py` output |
| `<row ids>` | real ids from `runs/wrong.csv` | `score_sample.py --wrong-out` |
| `<hypothesis>` | one cause, one sentence | your reading of the wrong rows |
| `<file:function>` | the one place the change goes | the code |
| `<HHMM>` | time stamp for the run file | the clock |
| `<code dir>` | the folder holding your shipped code | e.g. `code/` |
| `<line>` | a line number an agent or script reported | the finding you are quoting |
| `<queue ids>` / `<dropped ids>` | experiment ids from the queue you approved or dropped | `docs/experiments.md` queue |
| `<reason>` | your reason, in your words | you |
| `<baseline csv>` | the current baseline file | `runs/baseline_<HHMM>.csv` |
| `<budget>` | the most you will spend on Class B runs, e.g. `$3` | your budget |
| `<minutes>` | the time box for the loop (default 90) | `docs/STATUS.md` |

## 01 Kickoff (hour 0)

```
Starter is cloned. Before anything else, read AGENTS.md end to end and set up logging exactly as it says:
path <log path>, SESSION START plus an entry for this turn, tool= and model= from the runtime, not guessed.
Verify with <skills>/hackerrank-orchestrate-kickoff/scripts/check_log.py <log path> --fields tool,model and paste the result.
Then run draft_contract.py --labels <labels csv> --input <sample csv> --statement problem_statement.md and walk me through
docs/CONTRACT.draft.md field by field against problem_statement.md: columns in order, <id col>, allowed values,
required files, every unknown as ASSUMPTION. I confirm each field and rename it to CONTRACT.md myself. Profile with profile_data.py --sample <sample csv> --labels <labels csv> --eval <eval csv>.
No solution code this hour. Do not touch AGENTS.md.
```
Good follow-up if it goes wrong: "check_log says `FAIL fields: line 6 ('…'): 0 model= lines (need exactly 1)`. Fix that entry and every later one, re-run check_log, and show me 0 FAIL before we continue."

## 02 Design options (hour 1, cap 2 hours)

```
Give me 2-3 design options before any code. For each: the read-only tools (name, args, return type),
the <submit fn> schema with enums and evidence ids, the rule table that computes <label col>, and what the gate checks.
One line of tradeoff each, then your recommendation, then wait for my pick. I'll write the choice into docs/DECISIONS.md.
Default shape is the build skill's: tools -> model loop with a call cap -> <submit fn> -> deterministic engine -> gate.
Hard stop for design at hour 3. No second agent and no framework unless you can show what it buys.
```
Good follow-up if it goes wrong: "Option B has the model returning `status` directly with no rule table. That's the 'model decides' shape the rubric marks down. Redo B so code computes `<label col>` from typed fields."

## 03 Thin slice (hours 3-5)

```
Build the thinnest end-to-end slice for 3 rows of <sample csv>: <tool names> -> run_agent(row) with cap <cap>
-> <submit fn> -> decide/engine.py -> decide/gate.py -> writer/csv_writer.py with atomic rename.
Stub what you must, but every row must produce a valid line. Show me the tool trace for each row.
Verify: <skills>/hackerrank-orchestrate-test-fix/scripts/preflight.py --contract docs/CONTRACT.md output.csv, 0 FAIL.
Don't widen to all rows until I've seen the 3 traces.
```
Good follow-up if it goes wrong: "Row `<row ids>` crashed with `KeyError: 'evidence_ids'` in the gate. A bad row must become a fallback row, not a crash. Add validate -> retry once -> fallback, and show the row it writes."

## 04 Full run + bank (by hour 8)

```
Run <run cmd> on every row of <eval csv>. Then preflight.py --contract docs/CONTRACT.md output.csv must show 0 FAIL.
Report rows written, fallback rows, cost so far, and the 3 slowest rows.
Copy the passing file to banked/output_<HHMM>.csv and never overwrite anything in banked/.
Update docs/STATUS.md with phase, gate passed, the numbers and the next step.
Don't change any logic in this step, even if you spot a bug: write it down for the next one.
```
Good follow-up if it goes wrong: "preflight says `FAIL ids: 3 missing, e.g. ['<row ids>']`. Find why those rows were dropped, not just re-add them, then re-run and re-bank."

## 05 Noise floor + baseline (hour 8)

```
Freeze a baseline: copy output.csv to runs/baseline_<HHMM>.csv.
Re-run 30 sample rows twice with the cache off into runs/cold1.csv and runs/cold2.csv,
then noise_floor.py runs/cold1.csv runs/cold2.csv --id-col <id col> --field <field>.
Score with score_sample.py output.csv <labels csv> --id-col <id col> --field <field> --wrong-out runs/wrong.csv.
Group wrong rows by confusion pair and split them into Class A (our code) and Class B (model misread), with row ids.
No fixes yet. Write the numbers into docs/experiments.md labelled MEASURED.
```
Good follow-up if it goes wrong: "The noise floor came out 0 but the adapter is cached. That proves the code is deterministic, not the model. Re-run with live calls and report the real flips."

## 06 One change (hours 8-14, repeat)

```
Baseline is <N>/<M> on <field>, noise floor <N> rows. Rows <row ids> share one confusion: <hypothesis>.
Write the change record in docs/experiments.md first: CHANGE, CLAIM, METRIC, BASELINE, BLAST RADIUS, COUNTERFACTUAL.
Then change only <file:function>. Re-run (from cache if it's Class A) and show
rerun_diff.py runs/baseline_<HHMM>.csv output.csv --id-col <id col> --labels <labels csv> --field <field>.
Keep only if the gain beats the noise floor and BROKE is 0; otherwise revert and record the verdict anyway.
No rule may mention a sample id or value: coupling_scan.py must still pass.
```
Good follow-up if it goes wrong: "rerun_diff shows `BROKE 2: <row ids>`. Revert, then tell me why those two rows depended on the old behaviour before we try again."

## 07 Attack (hours 14-18)

```
Delegate to the adversary agent: generate variants with adversarial_rows.py --id-col <id col> --text-col <text col>
--target <allowed values> --out runs/adversarial.csv, read the tools, prompt, schema, rule table and gate,
and report paths from untrusted text to <label col> with file:line and a reproducing input.
Show me the ranked list. I'll pick which to fix. Then fix only the top one and add a test that feeds its reproducing input
and asserts <label col> doesn't change. Re-run preflight on the adversarial output.
```
Good follow-up if it goes wrong: "Finding 1 says injected text reaches `decide/engine.py:<line>` through the `notes` field. The engine must read typed fields only. Remove that read, don't add a keyword filter, and show the new test passing."

## 08 Justifications (hours 14-18)

```
Pull the 20 weakest justifications from output.csv: preflight.py flags plus the shortest and most repeated texts.
Grade each against hackerrank-orchestrate-test-fix/references/justification.md: cites evidence ids opened this run,
says what's uncertain, explains escalations, never contradicts <label col>.
Show me a table: id, problem, proposed rewrite rule. Fix the template or the fields it's built from, not individual rows.
Labels must not change: rerun_diff.py with --field <label col> has to show 0 label changes.
```
Good follow-up if it goes wrong: "Row `<row ids>` now says 'verified deletion' but its status is INCOMPLETE. That's a contradiction, and those get capped. Build the sentence from the gate's fired rule, not from the model's text."

## 09 Freeze + package (hours 20-22)

```
Feature freeze. Delegate to the simplifier agent for dead code, analysis code in the shipped path and functions over 60 lines,
ranked by points per minute. I'll pick the cuts; each must show 0 changed rows in rerun_diff.py against banked/.
Then fill docs/submission-contract.json and run package_submission.py --repo . --contract docs/submission-contract.json
--out submission_v1 --clean-room "<run cmd>" with the cache as --clean-room-data.
Walk hackerrank-orchestrate-package/references/release-checklist.md and mark each item PASS, FAIL or UNKNOWN. I upload, not you.
```
Good follow-up if it goes wrong: "Clean room says `FAIL clean-room: regenerated output.csv differs`. Show me the first differing row and which file the fresh unzip was missing."

## 10 Interview drill (from hour 14)

```
Run interview_drill.py <code dir> --constants docs/CONSTANTS.md --worst runs/wrong.csv --out docs/interview-drill.md.
Every constant it lists gets a provenance row in CONSTANTS.md. Don't upgrade a JUDGEMENT to MEASURED.
Then delegate to the judge agent for a mock: one question at a time, verified / unsupported / wrong with file:line.
Afterwards help me rewrite my weakest answer in plain words: direct answer, one concrete detail, the tradeoff, the limitation.
Don't write my answers for me before I've tried them out loud.
```
Good follow-up if it goes wrong: "The judge marked my answer on `<cap>` unsupported: I said 'tuned on samples' but there's no sweep in experiments.md. Help me say honestly that it's a BOUND and what I'd measure next."

## 11 Optimize mode (from hour 8-9)

```
Start optimize mode. Here is my approved queue, in this order: <queue ids>. I dropped <dropped ids> because <reason>.
Use runs/split.json, runs/noise.json and baseline <baseline csv>; don't re-split or re-measure the floor mid-loop.
One change per item, then experiment.py --git with --split runs/split.json --noise-floor runs/noise.json;
Class B items go through prompt_ab.py --repeats 2 --max-cost <budget> first.
Follow the verdict: KEEP commits locally; on REVERT show me the git restore command and wait for my OK.
Stop at an empty queue, 3 reverts in a row, ceilings under the floor, <minutes> minutes, <budget>, or hour 18,
then run history.py --markdown and propose the next queue. Never change a prompt or rule for one row.
```
Good follow-up if it goes wrong: "experiment.py says `REVERT — overfitting: tune gain but check dropped (decision check -2 beyond floor 0)`. Restore it, and tell me which tune rows the change was really fitting before we queue anything similar."

## 12 Code quality pass (hours 14-18, and before the freeze)

```
Code quality pass on <code dir>, no behaviour changes. Rules: <skills>/hackerrank-orchestrate-build/references/code-quality.md.
Run <skills>/hackerrank-orchestrate-test-fix/scripts/code_quality.py <code dir> main.py --exclude "tests/*" --exclude "analysis/*",
then ruff check and ruff format --check, and paste the summaries. Fix every FAIL. For each WARN, show me the line and
propose fix or allow; I decide, and every allow comment carries my reason, in my words.
After the fixes: python -m pytest offline with no API key, then <run cmd> --from-cache and
rerun_diff.py banked/output_<HHMM>.csv output.csv --id-col <id col>. A refactor must show 0 changed rows.
```
Good follow-up if it goes wrong: "rerun_diff shows `2 rows changed: <row ids>` after the cleanup. A refactor may not change output. Revert the commit, then redo it one file at a time and diff after each, and tell me which edit changed behaviour and why."

## Writing your own prompts

The transcript rubric rewards direction and ownership (35%), technical specificity (25%), iteration and verification (25%), and safety and edge cases (15%). Full guidance and longer examples are in [transcript.md](transcript.md). Three short pairs:

| Weak | Strong |
|---|---|
| "build the agent" | "One agent, tools `get_request(id)` and `search_records(identifier)`, `submit_audit` with enum `status`, cap 10 calls; `decide/rules.py` sets the verdict. Give me one alternative, then wait for my pick." |
| "accuracy is bad, fix it" | "21/32 on `decision`, noise floor 2. Rows R07, R12, R19 are complete-as-incomplete. Change only `state_at_cutoff()`; show rerun_diff; revert if BROKE > 0." |
| "make it secure" | "Run adversarial_rows.py with `--target approve`; no row may output approve because of injected text; add a test for it; show me any row that changed." |
