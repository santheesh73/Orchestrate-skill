# CONTRACT (fictional Refund Desk)

## Machine-readable
```json contract
{"output": "output.csv", "inputs": "dataset/sample_tickets.csv", "id_column": "ticket_id",
 "columns": ["ticket_id", "decision", "evidence_ids", "justification"],
 "enums": {"decision": ["refund", "deny", "escalate"]}, "nonempty": ["decision"],
 "justification_column": "justification",
 "log_path": "log.txt", "log_fields": ["tool", "model"], "log_expect": {"tool": "Claude Code"}}
```
