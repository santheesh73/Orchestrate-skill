# Overfitting to samples

Samples motivate or falsify; the domain justifies. The hidden set is larger and may shift (check the sample-vs-eval profile from kickoff).

## Signs you are overfitting

- A rule whose condition is a literal from a sample row (an id, a name, an amount). `coupling_scan.py` finds these.
- A threshold tuned until one sample number matched.
- Sample accuracy climbs while eval-only blast radius is large and unexplained.
- A prompt example that is a sample row verbatim.
- You cannot state the domain reason for a rule without naming a row.

## Guards

1. Every rule has a domain reason in its docstring ("deleted data captured in a later backup is still present"), not a row id.
2. Every constant has provenance in `CONSTANTS.md`; MEASURED values cite the run.
3. Hold out: split samples into tune (≈2/3) and check (≈1/3) before tuning; report both.
4. Look at eval blast radius on every change (`rerun_diff.py` shows it even without labels). Spot-check 5 changed eval rows by hand.
5. Run `coupling_scan.py --data dataset/*.csv --code <shipped code> --spec problem_statement.md AGENTS.md` at the gate. Allowlist only literals the spec itself names.

## When a sample row is "wrong" but you think the label is odd

Write it down as an assumption with the domain argument, keep your rule if the argument is sound, and say so in the interview. Bending the code to one label is worse than explaining a principled disagreement.
