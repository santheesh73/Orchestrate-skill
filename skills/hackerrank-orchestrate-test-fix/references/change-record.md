# Change records

Iteration & verification is 25% of the transcript score, and "what did you try that didn't work?" is a standard interview question. The change record makes both visible.

## Template (append to `docs/experiments.md`)

```
### E7 — 14:20 — compare recorded_at as well as captured_at in state_at_cutoff()
CHANGE:         decide/state.py::state_at_cutoff — require recorded_at <= cutoff too
CLAIM:          backups captured before but recorded after the cutoff are being counted as present
METRIC:         decision accuracy on 32 sample rows (score_sample.py)
BASELINE:       21/32 (runs/baseline_1405.csv) · noise floor 2/30 rows (E1)
CEILING:        6 rows in this confusion class (wrong.csv: complete->incomplete, R07 R12 R19 R22 R25 R30)
RESULT:         26/32 · rerun_diff: FIXED 5, BROKE 0, CHURN 0 · blast radius 5/32 sample, 41/400 eval
BLAST RADIUS:   eval rows changed 41 — spot-checked 5, all have late-recorded backups
COUNTERFACTUAL: reverting the line restores 21/32 exactly (from cache)
VERDICT:        KEEP (gain 5 > noise floor 2; BROKE 0)
```

A rejected change gets the same record with `VERDICT: REVERT — <why>`.

## Rules

1. **Noise floor before the first change.** Measured once with `noise_floor.py` (≥2 cold runs, ~30 rows), reused after.
2. **Ceiling before effort.** If the confusion class has fewer rows than the noise floor, move on.
3. **One change per record.** Two changes at once cannot be attributed.
4. **Whole-output diff,** not just the rows you were looking at. Eval rows count too (blast radius) even without labels.
5. **Keep rule (with the holdout split):** KEEP only if the gain on **tune** beats the tune noise floor, **check** does not drop by more than the check noise floor, and BROKE = 0 or each broken row is explained by the claim. A tune gain with a check drop is overfitting: REVERT. The split comes from `split_samples.py` (`runs/split.json`); the floor per part is the number of that part's ids that flipped in `runs/noise.json`. Study tune rows; only score check rows. `experiment.py` applies this rule.
6. **Counterfactual:** reverting must restore the baseline (exactly, when replayed from cache). If it doesn't, the harness is lying; fix that first.
7. **Class A vs B.** A = code/rules (deterministic, re-grade from cache, free). B = model perception (prompt/tool change, paid re-run, compare against the noise floor). Report which.
8. **Ablation once:** disable a component, show its effect stops, record it as an experiment.

## Resolution table

| Tune gain vs tune floor | Check change | BROKE | Verdict |
|---|---|---|---|
| > floor | held (drop ≤ check floor) | 0 | KEEP |
| > floor | held | >0, each explained by the claim | KEEP, note rows (`--explain-broke`) |
| > floor | held | >0, unexplained | REVERT, investigate |
| > floor | drops by more than the check floor | any | REVERT: overfitting to tune |
| ≤ floor | any | any | REVERT (not evidence), unless it fixes a contract/safety defect |
| contract or safety defect fixed (`--fixes-defect`) | held | 0 | KEEP even at 1 row; it was a bug, not tuning |
| any | any | any, but preflight FAILs | REVERT: contract break |
