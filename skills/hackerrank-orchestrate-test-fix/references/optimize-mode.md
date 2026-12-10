# Optimize mode: a bounded improvement loop the participant directs

Optimize mode runs the change-record loop as a series of measured rounds. Claude proposes and runs; the participant approves the queue and every git restore. Start it once a banked, preflight-clean `output.csv` exists, and propose the first queue **no later than hour 9**.

## 1. Prepare (once)

Check that these exist. Create any that are missing **only after the participant says OK**, because each one fixes what every later comparison is measured against:

| File | Command | Note |
|---|---|---|
| `runs/split.json` | `split_samples.py <sample input> <labels> --id-col <id> --stratify <label field>` | never re-split mid-loop |
| `runs/baseline_<HHMM>.csv` | copy the banked output | never overwritten |
| `runs/noise.json` | 2+ cold runs, then `noise_floor.py runs/cold1.csv runs/cold2.csv --id-col <id> --field <f> --json-out runs/noise.json --mode live` | `--mode cached` only proves code determinism |

Then `score_sample.py runs/baseline_<HHMM>.csv <labels> --id-col <id> --field <f> --split runs/split.json --part tune --wrong-out runs/wrong.csv`, and group the wrong rows by confusion pair. Read 3–5 tune rows in full. Never read check rows.

## 2. Propose a queue

Write 3–6 items into the queue at the top of `docs/experiments.md` (format in `optimization-levers.md`), each with: pattern, lever, the rows it targets (its ceiling), Class A or B, estimated cost. Order by ceiling ÷ cost. Drop any item whose ceiling is not above the tune noise floor, and say so.

## 3. The participant approves the queue

Show the queue and wait. The participant may reorder, drop or add items. Write their decision and their reason into the queue header (`approved by … at …: "…"`). This approval is the ownership moment: the log must show their choice in their words.

## 4. Loop over approved items, one at a time

1. Mark the item `running`. Implement exactly one change, in the file named in the item.
2. Measure:
   - Class A: `experiment.py --id E<n> --hypothesis "…" --change "<file>::<function> — …" --class A --baseline <current baseline> --run-cmd "<run cmd> --out {out}" --labels <labels> --id-col <id> --field <f> --split runs/split.json --noise-floor runs/noise.json --ceiling-rows <ids> --git`
   - Class B: `prompt_ab.py --a-name <old> --b-name <new> --run-cmd-a "…" --run-cmd-b "…" --rows tune --repeats 2 --est-cost-per-row <x> --max-cost <budget> --yes …`, then, if B wins, one `experiment.py` round with the B run command so the check part and the record are covered.
3. Follow the verdict:
   - KEEP: `--git` has committed it locally; `runs/E<n>.csv` is the new baseline for the next item.
   - REVERT: show the printed `git restore -- …` command and run it after the participant agrees.
4. Print the summary and one sentence: what this round taught us (for the transcript and the interview).
5. Update the item's status in the queue.

## 5. Stop when any of these is true

- the queue is empty
- 3 REVERTs in a row
- every remaining ceiling is under the noise floor
- the time box ends (default 90 minutes; the start time is written in `docs/STATUS.md`)
- the cost budget is reached (`prompt_ab.py --max-cost`, or COST: totals in `history.py`)
- the clock passes hour 18

Then: `history.py runs/history.csv --markdown`, bank the best output (`banked/output_<HHMM>.csv`), update `docs/STATUS.md`, and **propose** (do not start) the next queue.

## Hard limits inside the loop

- Never change a prompt or a rule for a single row.
- Never edit labels or the dataset.
- Never change the split or the noise floor mid-loop.
- Never skip preflight (experiment.py refuses to run without a contract).
- A contract or safety fix is KEEP even at 1 row (`--fixes-defect`), if check holds and nothing breaks.
- Few-shot examples are synthetic, never copied from sample rows; `coupling_scan.py` must still pass at the end.
