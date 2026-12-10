# FAILURE MODES (this submission)

| Failure | Trigger | Detected at | Handling | Test |
|---|---|---|---|---|
| Model invalid submit | schema violation | gate | 1 corrective retry → conservative row, reason in justification | tests/test_gate.py::test_invalid_submit_falls_back |
