# Trigger eval: a 10-minute manual run

CI only checks that `triggers.json` is well-formed. This protocol checks that Claude Code actually loads `hackerrank-orchestrate` for the prompts it should, and not for the others. Run it after installing or changing the skills, and once before the event.

## Setup (2 minutes)

```bash
bash install.sh
```
```bash
mkdir -p ~/scratch/trigger-eval && cd ~/scratch/trigger-eval
```
Use an empty folder: a starter repo's files would make every prompt look like Orchestrate.

## Run (about 30 seconds per prompt)

For each entry in `evals/triggers.json`, in order:

1. Start a **fresh** session in the scratch folder (`claude`), so earlier prompts don't leak.
2. Send the `query` text exactly.
3. Watch for the skill load (Claude Code shows the skill name when it loads one), or ask afterwards: "Which skills did you load for that message?"
4. Record `loaded` or `not loaded`. Stop the session; don't let it start work.

## Record

Write `evals/results-YYYY-MM-DD.md` with today's date:

```markdown
# Trigger eval YYYY-MM-DD
Claude Code version: <claude --version>   Model: <model the session reports>

| # | should_trigger | loaded | pass | query |
|---|---|---|---|---|
| 1 | true | loaded | PASS | I just got the Orchestrate starter repo. Where do I start? |
```

A row passes when `loaded` matches `should_trigger`. Under **Misses**, copy each failing query. For a missed positive, add the missing phrasing to the master skill's `description` (keep it under 1024 characters) and note why in `CHANGELOG.md`. For a false positive, add the case to the description's "Do not use for" sentence. Re-run only the failing rows.

Results are a sample of one model on one day: label them MEASURED with the date and version, and re-run after a Claude Code update.
