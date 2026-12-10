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

## Problem understanding & judgement (25%)

- What makes this problem hard? Which rows are genuinely ambiguous?
- What did you consider and reject? What numbers killed it?
- Where does the spec contradict itself, and how did you resolve it?
- Why a single agent with tools rather than a pipeline / multi-agent system?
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

## Topic cards to prepare (one each, plain words)

Architecture · the model's role · tools · schema · rule table · gate · failure handling · cache & determinism · evaluation & noise floor · one rejected change · one kept change · safety/injection · cost · limitations · what you'd do next.
