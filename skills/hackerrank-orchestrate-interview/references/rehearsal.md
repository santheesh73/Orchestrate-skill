# Rehearsal

## Walkthrough: trace one input through the system

Pick a real sample row with an interesting path (a gate repair or an escalation). Write it out once, then say it aloud in about two minutes.

```
Row <id> from <input file>: "<short description of the input>".
1. Entry: main.py reads the row, validates it (<validator>), checks the cache key <short hash>.
2. Loop: run_agent sends the system prompt v<k> and the fenced row. The model calls
   <tool>(<args>) -> <result ids>, then <tool>(<args>) -> <result ids>  (<n> calls of <cap>).
3. Submit: submit_<x>{<field>=<value>, evidence_ids=[…], uncertain=<b>}.
4. Engine: rule <name> fires because <domain fact>; it reads {<fields>}.
5. Gate: model said <v1>, engine <v2> -> <agree | repaired | escalated>, cited ids all opened.
6. Writer: row written as <the actual CSV row>; justification "<text>".
Cost: <tokens>, <$>. Replay from cache: identical.
```

Check every name against the code before rehearsing. If a step does not exist in the code, do not say it.

## Mock interview protocol (Claude runs it)

1. Ask one question at a time, from `docs/interview-drill.md` and `judge-topics.md`, mixing sub-weights. Start with the walkthrough.
2. Wait for the full answer. Do not prompt or hint.
3. Check the answer against the code and run files. Note: factual errors (with file:line), missing concrete detail, missing tradeoff, missing limitation, jargon, length.
4. Follow up on the gap ("You said the cap is tuned — CONSTANTS.md says BOUND. Which is it?").
5. After ~10 questions or 30 minutes: give per-answer notes (strong / fix), the weakest answer, and a rewritten version in the participant's own words for them to say back.
6. Record questions, notes and the rewrite in `docs/interview-notes.md`.

Any score given is a practice estimate, never a prediction of the official judge.

## Day-of notes

- Have `docs/STATUS.md`, `DESIGN.md`, `CONSTANTS.md` and the walkthrough open.
- It is a voice interview: speak in full sentences; name files and numbers.
- Raise your two biggest limitations yourself before you are asked.
- Write down the questions you were asked within an hour afterwards (past runs lost this; master `failure-modes.md` F4).
