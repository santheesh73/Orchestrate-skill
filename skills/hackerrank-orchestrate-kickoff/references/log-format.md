# Log format

The log is the chat transcript the judge scores (10%). An invalid entry can make it worthless. **This edition's `AGENTS.md` is the only authority**; the formats below are history.

## Seen so far (VERIFIED from the official starters)

| Edition | Path | Required per entry |
|---|---|---|
| May, June | `$HOME/hackerrank_orchestrate/log.txt` (Windows `%USERPROFILE%\hackerrank_orchestrate\log.txt`) | `tool=` |
| August | `$HOME/hackerrank_orchestrate_august26/log.txt` | `tool=` |
| September | `<dir containing AGENTS.md>/log.txt` | exactly one non-empty `tool=` naming the harness (not generic, not a model) |
| October | `<dir containing AGENTS.md>/log.txt` | exactly one `tool=` **and** exactly one `model=` (exact id; `unknown`, a family name or a guess is invalid) |

Shape used since September (check it against your `AGENTS.md`):

```
## [2026-10-24T18:05:00+05:30] SESSION START

tool=Claude Code
model=<exact model id from the runtime>
Repo Root: …
…

## [2026-10-24T18:10:00+05:30] Plan the architecture

User Prompt (verbatim, secrets redacted):
<the participant's message>

Agent Response Summary:
…
Actions:
* …
Context:
tool=Claude Code
model=<exact model id>
```

## Getting the values right

- `tool=`: the harness writing the entry. In Claude Code that is `Claude Code`. Not "AI", not "Claude", not a model id.
- `model=`: the exact id the runtime reports for that turn (session metadata or the harness's model setting). If the model changes mid-session, the next entry carries the new id.
- Timestamps ISO-8601 with offset, non-decreasing. The log is append-only: never rewrite earlier entries.
- Redact secrets in the verbatim prompt block.

## Verify

```
python scripts/check_log.py <path> --fields tool,model --expect "tool=Claude Code"
python scripts/check_log.py --contract docs/CONTRACT.md      # same, values from CONTRACT.md
```

If the entry format differs, pass `--entry-regex` and `--prompt-header`. Run it at kickoff, at every gate and before packaging. A FAIL is fixed by appending a correct entry and noting the correction; never by editing history unless `AGENTS.md` allows it.
