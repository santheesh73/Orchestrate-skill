# What the AI judge asks, by sub-weight

The judge has your code, CSV and transcript. Expect questions grounded in them. Longer, specific answers correlated with higher interview scores (r ≈ 0.6 for total words and specificity, post-mortem); very short answers correlated negatively.

## Technical depth & ownership (40%)

- Walk me through one input from file to output row.
- Where exactly is the model called? What is it allowed to decide? What does code check after it?
- Why these tools? What does each return when nothing matches?
- What is in your submit schema and why those fields?
- How does your rule table decide ties / precedence? Why that order?
- Explain constant `<X>` (file:line). Where did the value come from?
- How do you know a cited evidence id was actually read?
- What happens when the model returns invalid output twice?
- Which parts did you design, and which did the AI generate? How did you check them?
- Why a dataclass (or TypedDict) at the model boundary instead of passing the JSON through?
  *Answer pattern:* name the type and its file:line (`agent/schema.py:<line>` `Observation`), say the model's output is parsed once there, say what that buys (an invalid field fails at the boundary with a row id, the engine reads typed fields only, the `reads` test can work), and give the measured failure it caught (e.g. "3 schema retries on the eval run, 0 reached the engine").
- Where can an exception escape your code?
  *Answer pattern:* "Nowhere per row": point to the one broad catch at `agent/runner.py:<line>` (`run_row`), say what it logs and the fallback row it writes, name the specific catches below it (parse, timeout, rate limit) with file:line, and cite the fallback test and `code_quality.py` showing no other broad or bare except. Say what *can* still stop the run (budget exhausted: by design, exits non-zero after writing fallback rows).

## Problem understanding & judgement (25%)

- What makes this problem hard? Which rows are genuinely ambiguous?
- What did you consider and reject? What numbers killed it?
- Where does the spec contradict itself, and how did you resolve it?
- Why a single agent with tools rather than a pipeline / multi-agent system?
- Why no agent framework?
  *Answer pattern:* the tool loop is the architecture and fits in one function (`agent/loop.py:<line>`, N lines); a framework would hide the call cap, the forced `submit_*` and the cache key the judge wants to see; one SDK pinned in `requirements.txt:<line>`; name what you would have gained (tracing, retries) and where you built the small version instead (file:line). If `DECISIONS.md` records the choice, cite its row.
- What would you do with another day?
- How does sample accuracy relate to the hidden set?

## Communication clarity (20%)

- Explain your architecture to a non-engineer in one minute.
- Summarise your evaluation results.
- (Any question: the judge scores structure, plain words, and getting to the point.)

## Honesty & self-awareness (15%)

- What are the biggest limitations? Which rows does each affect?
- Where does your determinism guarantee stop?
- What didn't you test?
- Where did you overfit, or how do you know you didn't?
- What would break first on a different dataset?

## Official outline of the judge's flow (from HackerRank's own description)

Source: [HackerRank, "Behind the scenes of HackerRank Orchestrate"](https://www.hackerrank.com/blog/behind-the-scenes-of-hackerrank-orchestrate/), read through search results on 2026-12-15 (the page itself was not fetched here, so treat the wording as INFERRED). This is the judge's structure, **not** questions reported by participants; no participant-reported questions were found, so none are listed.

| Stage the judge covers | Prepare | Sub-weight |
|---|---|---|
| Opening pitch | A 60-second answer: the problem, the design in one sentence, the one decision you are proudest of | Communication 20 |
| Problem framing and failure modes | What the task really asks, which rows are hard, what fails and how the system fails honestly | Understanding & judgement 25 |
| Technical deep-dive: code and testing | Walk one input through the system; where the model is called; what code validates; which tests prove which guarantee | Depth & ownership 40 |
| Production viability and monitoring | What you would log, alert on and change before real traffic; cost per request; what drifts | Understanding & judgement 25, honesty 15 |
| How you worked with your AI tools | Where you directed, where you pushed back, one thing the AI got wrong and how you caught it | Depth & ownership 40, honesty 15 |

## Topic cards to prepare (one each, plain words)

Architecture · the model's role · tools · schema · rule table · gate · failure handling · cache & determinism · evaluation & noise floor · one rejected change · one kept change · safety/injection · cost · limitations · what you'd do next.
