# Refund Desk (fictional)

Build an agent that decides each refund ticket in `dataset/tickets.csv`.

## Output
Write `output.csv` with exactly these columns, in this order:
`ticket_id`, `decision`, `evidence_ids`, `justification`

- `decision` must be one of: `refund`, `deny`, `escalate`
- `evidence_ids`: policy ids separated by `;`, in ascending order, empty when none
- `justification` must cite the evidence used
- One row per ticket in `dataset/tickets.csv`.

`dataset/sample_tickets.csv` has 6 sample tickets; `dataset/sample_output.csv` holds their correct outputs.
