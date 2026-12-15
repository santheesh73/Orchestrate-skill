# The evaluator (when the edition asks for one)

December asks you to "write and run evals for the whole agent" and to give one verdict per scored `case_id` in `evaluation/evaluation.md`. Earlier editions only graded the output; this grades the *process*. It is also the best interview material you will have: it shows what you checked and what you did not.

## Build it as code, not as a second model

A deterministic evaluator is cheaper, repeatable and defensible. Use a model only for judgements code cannot make (is this creative claim supported by this frame?), and then label it MEASURED against a few hand-checked cases.

Read the agent's trace per case (tool calls, arguments, returned ids) and the row it wrote. Three stages, matching the statement:

| Stage | Question | Example checks (code) |
|---|---|---|
| Evidence | Did it retrieve the right brief and records, from the right scope, available at the cutoff? | every cited id was returned by a tool this run; every record's publication date is on or before `as_of`; scope ids belong to the request's `case_id` |
| Reasoning | Are metrics computed from the right records, and do claims follow? | recompute each stated metric from the cited rows and compare; a creative element is credited only when the comparison isolates it; a proposed test names arms, what is held fixed and which result would change the plan; test cost and timing present when the request gives prices or a date |
| Decision | Does the plan respect the objective and limits? | allocations sum plus `unallocated_budget_usd` equals the budget; no spend above ad or scope limits; only eligible markets, audiences and channels; secondary metric limit respected or the ad left unfunded |

## The report

One entry per scored case in `evaluation/evaluation.md`, starting with the case id (a table row, a heading or a list item), a verdict, a reason, and the relevant steps:

```
| case_id | verdict | reason and steps |
|---|---|---|
| case_01 | pass | brief and Boston records retrieved at as_of; cost per order recomputed 4.20 vs 4.20; allocations 180 sum to budget; return rate 7.1% under the 8% limit (steps 2, 4, 7) |
```

Add a short summary above the table: counts per verdict, the two failure patterns you saw most, and what the evaluator cannot check. A verdict of `fail` with an honest reason beats an all-pass report; the judge reads both the report and the code that produced it.

## Check it

`check_evaluation.py --cases <scored requests> --evaluation evaluation/evaluation.md --usage evaluation/usage_report.md --output output.csv`. It proves completeness and consistency, not truth: the verdicts must come from the evaluator's real run on the final output, and the usage figures from the run that produced the submitted CSV.

Run the evaluator against your own planted-defect rows too (an over-budget plan, a post-cutoff record cited): a verdict that never fails proves nothing.
