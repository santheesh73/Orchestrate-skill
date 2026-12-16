---
name: hackerrank-orchestrate-package
description: Hours 20–22 of HackerRank Orchestrate. Build the submission bundle (code.zip, output.csv, log.txt and any edition-required files) from an explicit file list with a SHA-256 manifest, scan for secrets and absolute paths, and prove reproducibility with a clean-room check that unzips into an empty folder, follows only the README, replays from cache and byte-compares output.csv. Use when the final output is ready, when the user says "package my submission", "make code.zip" or "check my submission before upload". Do not use for packaging this skill, for uploading (the participant uploads), or for generic zip creation.
---

# Package (hours 20–22)

Precedence: this edition's submission instructions (README, AGENTS.md, live page) define what is submitted. The example contract here is synthetic.

## Steps

Prompt: `../hackerrank-orchestrate/references/prompts.md` §09.

1. **Freeze.** Before freezing, delegate to the read-only `simplifier` agent for dead code and oversize functions; take only cuts that `rerun_diff.py` proves change 0 rows. Its list is a proposal the participant decides on. No new features from here (hours 22–24 are buffer). Final run done; `output.csv` passes `preflight.py --contract docs/CONTRACT.md`.
2. **Write the contract.** Copy `assets/submission-contract.example.json` to the challenge repo (e.g. `docs/submission-contract.json`) and fill it from this edition's rules: input, output, id column, exact columns, enums, explicit `code_files` (no globs; no dataset unless required; include the cache if the README replays from it), `required_code_files` (e.g. `evaluation/usage_report.md`), `artifacts`. Field reference: `references/contract.md`.
3. **Check without writing:**
   `python scripts/package_submission.py --repo . --contract docs/submission-contract.json --out submission_v1 --check-only`
4. **Build with the clean-room check:**
   `python scripts/package_submission.py --repo . --contract docs/submission-contract.json --out submission_v1 --clean-room "python main.py --from-cache" --clean-room-data dataset --clean-room-data cache`
   The command must be the README's own run command. The output folder must not exist; nothing is ever overwritten.
4b. **Transcript upload** (when the edition asks for `chat_transcript.zip`, as December does): stage sessions as `agent-trace/<tool>/...` per the starter's `agent_trace_instructions.md`, redact, then `python scripts/package_transcript.py --repo . --check-only` and without `--check-only` to build `agent-trace.zip` and `chat_transcript.zip` (root entries exactly `log.txt` and `agent-trace.zip`). It never overwrites; it prints `TRANSCRIPT BUILT`.
5. **Walk `references/release-checklist.md`** item by item, marking each PASS / FAIL / UNKNOWN with evidence.
6. **Hand over.** Report the bundle path, the manifest and remaining manual checks. The participant uploads.

## Guarantees kept from the previous version

Explicit file list only · no recursive catch-all · no dataset in code.zip unless listed · forbidden paths (`.git`, `.env*`, keys, caches, `.claude`) refused · symlinks and paths outside the repo refused · CSV checked for exact columns, unique ids, full input coverage, enums, blanks · `--check-only` writes nothing · staging + atomic rename · never overwrites · SHA-256 manifest of contract, sources, members and bundle · fixed zip metadata (same input → same zip).

New: secret and absolute-path scans on every shipped text file; the opt-in clean-room replay (the only time participant code runs).

## Hard rules

1. Never repair CSV values by hand; fix the producer and regenerate.
2. The script prints `PACKAGE BUILT`, never a readiness verdict. Unverified items stay UNKNOWN.
3. Uploading is the participant's action. No publishing, pushing or deploying from this skill.
4. Keep the banked submission until the new bundle is verified.

## Exit gate

| Check | Proof |
|---|---|
| Contract checks pass | `--check-only` → `CHECKED` line, exit 0 |
| Clean room reproduces output.csv byte-for-byte | `PASS clean-room` line |
| No secrets / absolute paths | `PASS scans` line |
| log.txt valid for this edition | `check_log.py --contract docs/CONTRACT.md` → 0 FAIL |
| Release checklist walked | every item PASS, or FAIL fixed, or UNKNOWN stated to the participant |
