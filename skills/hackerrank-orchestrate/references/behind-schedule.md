# Behind schedule: what to cut, in order

Trigger: no valid full `output.csv` by hour 8, or any gate more than 2 hours late. Bank whatever passes `preflight.py` first, then cut from the top of this list down until the clock fits.

1. **Model tiering, prompt caching tweaks, cost optimisation.** Nice, not scored much.
2. **Extra tools beyond two.** One search/read tool plus `submit_*` is a valid agent.
3. **Fancy retries.** Keep: retry once, then fallback row.
4. **Broad test suites.** Keep: one test per guarantee you will claim (injection can't reach text-blind rules; fallback row on model error; writer columns).
5. **Ablations beyond one.** One component switched off with its effect shown is enough to talk about.
6. **Polished docs.** Keep: README first screen (setup, env vars, one run command, where the loop is), CONSTANTS.md.
7. **Second-pass justification rewriting.** Keep: justifications cite evidence ids (that protects against the ~70 cap).

**Never cut:** valid `log.txt` entries, the contract columns, one row per id, the banked CSV, the interview drill (30% of the score; at least one mock), the clean-room package.

If the design phase is the problem (past runs overran here): stop at the current draft, choose the default architecture from the build skill, and write the open questions into `DECISIONS.md` as "deferred, measured later".
