# CONSTANTS

Every constant in shipped code, with where its value came from. Provenance:
SPEC (stated in the problem/contract) · MEASURED (from a run you can cite) · STANDARD (a documented convention) · BOUND (a safety/cost limit, not tuned) · JUDGEMENT (your call, untested).
Never describe a BOUND or JUDGEMENT value as "chosen after evaluation".

| Name | Value | File:line | Provenance | Source / evidence | What would change it |
|---|---|---|---|---|---|
| `MAX_TOOL_CALLS` | 8 | agent/loop.py:14 | BOUND | caps cost/latency; 95th pct calls/row = 5 on samples (MEASURED, run 10:40) | traces hitting the cap |
