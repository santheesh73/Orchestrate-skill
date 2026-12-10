# Enforcement kit: hooks, deny rules, read-only subagents

The master skill's hard rules are prose, and prose gets forgotten at hour 20. This kit turns four of them into checks Claude Code runs on its own. Install it at kickoff, after `docs/CONTRACT.md` exists. It is optional: confirm the starter allows local hooks first.

## What gets installed into `<starter>/.claude/`

| File | Event | What it enforces | Blocks? |
|---|---|---|---|
| `settings.json` → `permissions.deny` | every tool call | no edits to `AGENTS.md`; no reading or editing `.env` / `.env.*` (`.env.example` stays allowed); no `rm -r`/`rm -rf` on `banked/` | yes, the call is refused |
| `hooks/hook_gate.py` | `Stop` | the log check and, once `output.csv` exists, the output preflight both pass | yes, Claude must fix and continue |
| `hooks/hook_code_shape.py` | `PostToolUse` on `Edit\|Write\|MultiEdit` | the edited shipped source file has no function over 60 lines, no to-do markers, no absolute paths, no secrets (`code_shape.py`), and no bare/silent except, `print` outside `main()`, unused import or untyped public function (`code_quality.py --only …`) | never; a warning Claude sees |
| `agents/adversary.md`, `simplifier.md`, `judge.md` | on delegation | read-only reviewers (test-fix, package, interview) | never; they only report |

## Install

```
python ../hackerrank-orchestrate-kickoff/scripts/install_enforcement.py . --dry-run   # show the report and diff
python ../hackerrank-orchestrate-kickoff/scripts/install_enforcement.py .             # install / merge
```
(Use the installed path, e.g. `~/.claude/skills/hackerrank-orchestrate-kickoff/scripts/install_enforcement.py`.)

- No `.claude/settings.json` yet → the template is written.
- One exists → it is **merged**, never overwritten: deny rules are a union, hook groups are appended, every other key stays. The diff is printed; the old file is kept once as `settings.json.bak`. Show the participant the diff.
- A hook or agent file that already exists and differs is kept and reported `UNKNOWN`.
- Hook commands call `python3`. On Windows without `python3`, change the two `command` lines to `py -3 ...`.
- Restart the Claude Code session (or open `/hooks`) so the hooks load, and check deny rules in `/permissions`. The `.env.example` exception uses a `!` deny rule listed after `Read(./.env.*)`; confirm it there.

## Before installing (participant decides)

1. Read the starter's `AGENTS.md` and `problem_statement.md` for anything about hooks, settings or extra files under `.claude/`. If they forbid it, do not install.
2. Record the choice in `docs/DECISIONS.md` as the participant's: installed or not, and why. If `.claude/` ships in `code.zip`, say so there too.

## How the Stop gate decides (`hook_gate.py`)

1. `stop_hook_active` is true → allow (it can never loop).
2. `docs/.gate-off` exists → skip all checks and say the gate is off.
3. No ```json contract``` block in `docs/CONTRACT.md` → allow. Early kickoff is never blocked.
4. Run `check_log.py --contract docs/CONTRACT.md`; if the contract's output CSV exists, also `preflight.py --contract docs/CONTRACT.md <output>`.
5. Any `FAIL` line → exit 2. Claude reads the check name, the first 3 FAIL lines and the command to reproduce, and fixes the cause before it stops.

Scripts are found via `$ORCHESTRATE_SKILL_DIR` (the skills folder or a scripts folder), then `~/.claude/skills/hackerrank-orchestrate-*/scripts/`, then `~/.agents/skills/...`, then a `"skill_dir"` key in the contract block. If none is found, it warns once and allows the stop. A check that takes over 1.4 s is skipped with a warning.

Sample block message:

```
Orchestrate gate: log check FAILED, so this turn cannot end yet.
  FAIL fields: line 6 ('Build it'): 0 model= lines (need exactly 1)
  FAIL values: line 1 ('SESSION START'): tool='claude-sonnet' is a model name, not the harness; ...
  FAIL prompts: line 6 ('Build it'): empty or missing 'User Prompt' block
  ... and 2 more FAIL lines
Reproduce: python3 ~/.claude/skills/hackerrank-orchestrate-kickoff/scripts/check_log.py --contract docs/CONTRACT.md
Fix the cause. Do not disable the hook; docs/.gate-off is for emergencies and goes in docs/DECISIONS.md.
```

## When a hook blocks

Fix the cause. Never delete the hook, edit `settings.json` to remove it, or create `docs/.gate-off` silently. `.gate-off` is for an emergency the participant names (for example the last 20 minutes, a checker bug): they create it, write why in `DECISIONS.md`, and remove it after. Claude Code also stops honouring a Stop hook after it blocks 8 times in a row; if that happens, the gate is still failing, so say so.

## Limits (say these honestly in the interview)

- A deny rule guards Claude's own tools and the shell commands Claude Code recognises; it is not a sandbox. Another command can still touch a denied file.
- The gate checks the log and output shape, not accuracy.
