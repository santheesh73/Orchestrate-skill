"""Agent loop for the fictional Refund Desk: the model picks tools, code caps the calls."""

MAX_TOOL_CALLS = 6  # BOUND: caps cost per ticket
AUTO_REFUND_LIMIT = 500.0  # SPEC: policy P5


def run_agent(ticket, call_model, tools):
    """Let the model investigate one ticket and return its submitted observation."""
    messages = [{"role": "user", "content": ticket["message"]}]
    for _ in range(MAX_TOOL_CALLS):
        step = call_model(messages, tools)
        if step.get("submit"):
            return step["submit"]
        messages.append({"role": "tool", "content": tools[step["tool"]](**step["args"])})
    return {"decision_hint": "escalate", "evidence_ids": [], "uncertain": True}
