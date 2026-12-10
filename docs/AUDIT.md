# AUDIT — Orchestrate-skill v4 → v5

Date: 2026-12-10. Scope: every tracked file at commit `5ee502b` (≈1.2 MB, ≈350 KB markdown, 21-module `orchestrate_toolkit/`).
Rule: a file survives only if it serves a rubric line (Code / CSV / Chat / Interview sub-weight) or the skill's own quality (tests, CI, install, licensing).

## Participant inputs (Phase 1 interview, 2026-12-10)

| Question | Answer | Used in |
|---|---|---|
| Scores (Aug #1227, Sep solo, Oct #1640) | ≈50/100 overall; per-signal split UNKNOWN | `failure-modes.md` baseline |
| Where time went | Design phase overran | `failure-modes.md` F1, clock hard-cap on design |
| What the judge pushed on | Nothing recalled → UNKNOWN | interview skill: record questions during the mock |
| What broke | Output accuracy; `log.txt` | F2 (accuracy loop), F3 (log contract) |
| Build tool | Claude Code | defaults in kickoff/log skill (still model-agnostic for the agent) |
| Root `hackerrank-orchestrate/` | Fold into phase skills, delete root copy | tree below |

## Reference sources read (scratch clones, deleted after Phase 1)

Cloned OK: saai-syvendra (May #1), srshriv (Jun #1), swayam-mishra, bsrikumar855-dot/Orchestrate-loop (`kit/OCT-AUDIT.md`, `WINNERS-AUDIT.md`, `OCT1-TEARDOWN.md`), Aswin-Times, jash0803, NITISH-R-G, starters may/june/august/september/october 26.
**Not reachable:** `G26karthik/ghost-data-still-exists` (clone refused: private or removed). Its pattern is taken second-hand from `OCT1-TEARDOWN.md` and labelled INFERRED in `winner-patterns.md`.

Edition contract drift found (goes into `editions.md`):

| Edition | Task | Log path | Log fields |
|---|---|---|---|
| May | Support triage (3 corpora) | `$HOME/hackerrank_orchestrate/log.txt` | `tool=` |
| Jun | Multimodal damage-claim review; `evaluation/` folder required | `$HOME/hackerrank_orchestrate/log.txt` | `tool=` |
| Aug | WhatsApp notification router (multimodal) | `$HOME/hackerrank_orchestrate_august26/log.txt` | `tool=` |
| Sep | Buy or Wait (affordability); `evaluation/usage_report.md` required | repo root `log.txt` | strict `tool=` rule |
| Oct | Ghost Data (deletion audit); `sample_output.csv`; agent-trace ZIP instructions | repo root `log.txt` | `tool=` **and** `model=` |

Lesson: log location and required fields changed in 3 of 4 transitions → `check_log.py` must take path + fields as arguments, never a baked default.

## File decisions

Legend: K = KEEP, R = REWRITE, M = MERGE (into named target), D = DELETE. Rubric tags: CODE-arch / CODE-prompt / CODE-robust / CODE-rigor, CSV-acc / CSV-safety, CHAT-dir / CHAT-spec / CHAT-iter / CHAT-safety, INT-depth / INT-judge / INT-clarity / INT-honesty, SKILL (skill quality).

### Root files
| File | Dec | Reason | Serves |
|---|---|---|---|
| README.md (29 KB) | R | Too long; first screen must be pitch + 2-command install + first message + phase table | SKILL |
| LICENSE | K | Licensing | SKILL |
| CHANGELOG.md (32 KB) | R | Restart at 5.0.0; summarise ≤4.x in one section | SKILL |
| THIRD_PARTY_NOTICES.md | R | Credit every reference repo listed above | SKILL |
| VERSION | R | → 5.0.0 | SKILL |
| CONTRIBUTING.md, SECURITY.md | D | No contributors workflow; security rules live in package skill | — |
| MANIFEST.in, setup.py, selfcheck.json | D | Wheel packaging of the toolkit; judge never sees it | — |
| pyproject.toml | R | Minimal: pytest + ruff config only | SKILL |
| .gitattributes, .gitignore | K | Line endings / ignores | SKILL |
| install.sh, install.ps1 | new | Copy `skills/*` to `~/.claude/skills` (opt. `~/.agents/skills`) | SKILL |

### `orchestrate_toolkit/` (21 modules, ≈2.1k lines) — D
Installer, mentor, memory, release, v4_cli, adapters, scoring, etc. Claude only loads SKILL.md + references; this package is never read during a run. Logic worth keeping is already duplicated in the stdlib scripts (contract, preflight, records). Nothing folded beyond: `records.py` change-record fields → `change-record.md`; `security.py` secret patterns → `code_shape.py` / `package_submission.py`.

### `hackerrank-orchestrate/` (root master copy) — M then D
| File | Dec | Target |
|---|---|---|
| SKILL.md | M | `skills/hackerrank-orchestrate/SKILL.md` (rewritten; hard rules + "model describes, code decides" kept, architecture flipped to tool-loop default) |
| references/rubric.md | M | `master/references/rubric.md` (add all sub-weights, the 70-cap, tie-breaks) — all four signals |
| references/winning-approaches.md, archetypes/* | M | `winner-patterns.md` + `kickoff/references/archetypes.md` — CODE-arch |
| references/loop-patterns.md | M | `build/references/architecture.md` — CODE-arch |
| references/evaluation.md | M | `test-fix/references/change-record.md`, `overfitting.md` — CHAT-iter, CSV-acc |
| references/output-csv.md | M | `test-fix/references/justification.md` — CSV-acc |
| references/prompt-templates.md | M | `build/references/prompts.md` — CODE-prompt |
| references/interview.md | M | `interview/references/judge-topics.md`, `answer-patterns.md` — INT-* |
| references/self-score.md | M | `selfscore/references/rubric-checks.md` |
| references/starter-contract.md | M | `kickoff/references/contract-extraction.md`, `log-format.md` |
| references/behind-schedule.md | M | `master/references/behind-schedule.md` |
| references/edition-update.md | M | `master/references/editions.md` (update procedure section) |
| references/kit-repo.md, v4-workflow.md | D | Describe the deleted toolkit |
| assets/CONSTANTS.md, change_record.md, decision_log.md | M | `build/assets/CONSTANTS.md`, `DECISIONS.md`; change record → reference |
| assets/usage_log_schema.md | M | `build/references/model-adapters.md` (cost tracking) |
| assets/editions/*.json | M | Knowledge into `editions.md`; profiles replaced by `check_log.py` args |
| scripts/check_log.py | M | `kickoff/scripts/check_log.py` (path + required fields as args or from CONTRACT.md) — CHAT, contract |
| scripts/contract_extract.py | M | Procedure → `kickoff/references/contract-extraction.md`; its MUST/column line-grep → `profile_data.py --starter DIR` (hints with file:line) — CSV contract |
| scripts/preflight.py | M | `test-fix/scripts/preflight.py` (+ reads CONTRACT.md, generic-justification check) — CSV |
| scripts/rerun_diff.py | M | `test-fix/scripts/rerun_diff.py` (+ blast radius) — CHAT-iter |
| scripts/corpus_literals.py | M | `test-fix/scripts/coupling_scan.py` — CODE-rigor, INT-honesty |
| scripts/interview_drill.py | M | `interview/scripts/interview_drill.py` (+ worst rows) — INT-depth |
| scripts/experiment.py | M | Procedure in `change-record.md`; numeric part covered by `rerun_diff.py` + `score_sample.py` |
| scripts/usage_report.py | D | Edition-specific (Sep); described in `editions.md` |
| scripts/selfcheck.py, claim_audit.py | D | Replaced by selfscore skill checklist (file:line citations) |

### `skills/`
| Folder | Dec | Reason |
|---|---|---|
| hackerrank-orchestrate-design | M → build | Contains the wrong "loop only when it benefits" advice; content merged into build skill with the tool-loop default |
| hackerrank-orchestrate-evidence | D | Skill-effectiveness experiments; not a participant need |
| hackerrank-orchestrate-package | K + R | Keep `package_submission.py` guarantees; add clean-room, secret/abs-path scans, release checklist — CODE-rigor |
| hackerrank-orchestrate-practice | M → interview | Honesty rules + rehearsal kept — INT-* |
| hackerrank-orchestrate-toolkit | D | Points at a non-existent playbook and the deleted toolkit |

### `docs/` (25 files) — D except this audit
All are release reports, plans, V2/V4 evidence, coverage and install notes for the old architecture (`V4_*`, `UNIVERSAL-*`, `COMPETITIVE_*`, `HACKATHON_*`, `CLI.md`, `COVERAGE.md`, `INSTALL.md`, `TROUBLESHOOTING.md`, `integrations/`, `*.json`). Useful content (hackathon guide, practice) already merged via the root skill. `docs/AUDIT.md` = this file (R).

### Other trees
| Path | Dec | Reason |
|---|---|---|
| benchmarks/ | D | Synthetic toolkit benchmark |
| examples/ | D | Replaced by `tests/fixtures/starter_synthetic/` |
| integrations/ | D | Toolkit catalog |
| tools/ (12 scripts) | D | Old CI helpers; replaced by `tools/validate_skills.py` (one file, frontmatter/size/links/stdlib) — SKILL |
| evals/triggers.json | R | Keep good queries; reshape to 10+ positive / 5 negative — SKILL |
| evals/behavior/ | R | Reduce to 3 scenarios with expected first actions — SKILL |
| tests/test_submission_package.py, test_hostile_inputs.py | K + adapt | Package guarantees and hostile inputs — CODE-robust analogue |
| tests/test_scripts.py, test_edge_cases.py, test_experiment.py | M | Into per-script test files |
| tests/test_v4_*, test_cli_matrix, test_universal, test_audit, test_addons, test_tools, test_behavior_evidence, test_v2_evidence | D | Test deleted code |
| tests/fixtures/* | M | Into `starter_synthetic/` + small per-script fixtures; keep hostile CSVs |
| .github/workflows/validate.yml | R | ruff, pytest, `tools/validate_skills.py`; one OS matrix (ubuntu, windows) × py 3.10/3.13 |

## Proposed final tree

```
Orchestrate-skill/
├── README.md  LICENSE  CHANGELOG.md  THIRD_PARTY_NOTICES.md  VERSION  pyproject.toml
├── install.sh  install.ps1
├── docs/AUDIT.md
├── skills/
│   ├── hackerrank-orchestrate/            SKILL.md + references/{rubric,winner-patterns,editions,transcript,behind-schedule,failure-modes}.md
│   ├── hackerrank-orchestrate-kickoff/    SKILL.md + references/{contract-extraction,log-format,archetypes}.md + scripts/{check_log,profile_data}.py
│   ├── hackerrank-orchestrate-build/      SKILL.md + references/{architecture,tools,prompts,guardrails,model-adapters}.md
│   │                                      + assets/{DESIGN,DECISIONS,CONSTANTS,FAILURE-MODES}.md, README.md.tmpl
│   ├── hackerrank-orchestrate-test-fix/   SKILL.md + references/{change-record,justification,edge-cases,overfitting}.md
│   │                                      + scripts/{preflight,score_sample,rerun_diff,noise_floor,coupling_scan,code_shape,adversarial_rows}.py
│   ├── hackerrank-orchestrate-interview/  SKILL.md + references/{judge-topics,answer-patterns,rehearsal}.md + scripts/interview_drill.py
│   ├── hackerrank-orchestrate-package/    SKILL.md + references/{contract,release-checklist}.md
│   │                                      + assets/submission-contract.example.json + scripts/package_submission.py
│   └── hackerrank-orchestrate-selfscore/  SKILL.md + references/rubric-checks.md
├── tests/  test_<script>.py ×12, test_skills.py, conftest.py, fixtures/starter_synthetic/…
├── evals/  triggers.json, behavior.json
├── tools/validate_skills.py
└── .github/workflows/validate.yml
```

Deviations from the requested tree (need your OK):
1. `docs/AUDIT.md` stays as the record of this rebuild.
2. `tools/validate_skills.py` added: CI's frontmatter/size/link/stdlib checks need a script to live somewhere.
3. No `contract_extract.py`: contract extraction stays a reading procedure (the heuristic grep misfired on prose); `profile_data.py --starter DIR` prints candidate MUST/column lines with file:line as hints.
