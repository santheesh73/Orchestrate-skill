# Sources and credits

Everything in this repository is written for it under its MIT license. No code or prose is copied from the sources below. They were read on 2026-12-10 to learn patterns, which are described in this repo's own words (`skills/hackerrank-orchestrate/references/winner-patterns.md`). Read each source's own license before reusing anything from it.

## Organizer material

- HackerRank, "Behind the Scenes of HackerRank Orchestrate" (blog post-mortem): scoring weights, sub-weights, caps, tie-breaks, top-finisher behaviour.
- HackerRank, "Getting better at Orchestrate" guidance: README, validation, retries, logging and interview expectations.
- Official starter repositories `interviewstreet/hackerrank-orchestrate-may26`, `-june26`, `-august26`, `-september26`, `-october26`: edition contracts and log formats (`editions.md`).

## Participant repositories (patterns learned)

| Source | What was learned |
|---|---|
| github.com/saai-syvendra/hackerrank-orchestrate (May 2026 #1) | one agent with one search/read tool and a call cap; injection screening before the model; citations count only if opened this run; model tiering; escalate when in doubt |
| github.com/srshriv/Multi-Modal_Evidence_Review_System-Orchestrate_Winner (June 2026 #1) | a small tool set and a final `submit_verdict` tool |
| github.com/swayam-mishra/hackerrank-orchestrate (June #3, Aug #37) | "the model describes, plain code decides"; rule tables with `reads` sets and tests proving injected text cannot reach them; cached observations for offline re-runs |
| github.com/G26karthik/ghost-data-still-exists (Oct 2026 #1) | read-only tools → forced tool loop with a cap → `submit_*` → private deterministic engine → gate. Not reachable on 2026-12-10; learned second-hand from the orchestrate-loop teardown below. Its author describes it as source-available, read-and-learn only. |
| github.com/bsrikumar855-dot/Orchestrate-loop (`kit/OCT-AUDIT.md`, `kit/WINNERS-AUDIT.md`, `kit/OCT1-TEARDOWN.md`) | the Oct #50 self-audit (no tool loop, 11.5k-line zip, long functions, jargon-heavy interview prep), winners' code sizes, per-stage leaderboard figures |
| github.com/Aswin-Times/hackerrank-orchestrate-skills | master plan + phase gates, failure-routing table, stdlib checker scripts |
| github.com/jash0803/hackerrank-orchestrate-evaluator | four-signal self-evaluation; fetching each month's public starter (suggested as an optional deeper judge) |
| github.com/NITISH-R-G/hackerrank-orchestrate-skills | change-record discipline, negative controls for audits, provenance labels on constants (earlier versions of this repo also credited it) |

This project is unofficial and not affiliated with or endorsed by HackerRank.
