# Release checklist

Mark each line PASS / FAIL / UNKNOWN with the evidence. UNKNOWN is not a pass; tell the participant.

## Required artifacts (from this edition's instructions)
- [ ] `output.csv` at the required location, preflight 0 FAIL (`preflight.py --contract docs/CONTRACT.md`)
- [ ] `code.zip` built by `package_submission.py` with `PACKAGE BUILT` and a manifest
- [ ] Edition-specific files present (e.g. `evaluation/usage_report.md` in Sep; `agent-trace.zip` in Oct) — list them from CONTRACT.md
- [ ] Chat transcript / `log.txt` at the required path, `check_log.py --contract docs/CONTRACT.md` 0 FAIL, last entry written after the final run

## Code zip contents
- [ ] README first screen: one-line description, ≤3 setup/run commands, env vars, inputs, output, where the loop and the decision code are
- [ ] `.env.example` present; no `.env`, keys or credentials (`PASS scans`)
- [ ] Pinned dependencies (`requirements.txt` with versions, or lockfile)
- [ ] No hardcoded absolute paths (`PASS scans`; `code_shape.py` abs_paths PASS)
- [ ] Cache included if the README replays from it; replay costs 0 API calls
- [ ] No dataset bloat unless the instructions require it; no analysis/profiling code in the shipped path
- [ ] `code_shape.py` 0 FAIL; `coupling_scan.py` PASS
- [ ] `code_quality.py <shipped paths>` 0 FAIL, every remaining WARN allowed with a reason you can defend
- [ ] `ruff format --check` clean and `ruff check` 0 errors on the shipped code (UNKNOWN if ruff is not installed: say so)
- [ ] No generated files in the zip: no `__pycache__/`, `.pyc`, `runs/`, `cache/` (unless the rules allow it and DECISIONS.md says why), `logs/`, `*.csv` other than required outputs, notebooks (read the zip listing)
- [ ] Evaluation numbers present as Markdown prose (`evaluation/report.md` or README), labelled MEASURED

## Reproducibility
- [ ] `PASS clean-room` from the README's own command
- [ ] Offline tests pass from the clean-room unzip: in the unzipped copy, with no API key set, `python -m pytest` passes
- [ ] Output hash in the manifest matches the file being uploaded

## Last look
- [ ] Open the zip listing (`python -m zipfile -l submission_v1/code.zip`) and read it
- [ ] `docs/STATUS.md` updated: final numbers, bundle path, time
- [ ] Banked previous submission still on disk
