"""Deterministic decision rules: typed observation in, decision out."""


def decide(obs, amount, limit):
    """Return the decision for one ticket from typed fields only."""
    if obs.get("uncertain") or amount > limit:
        return "escalate"
    return "refund" if obs.get("evidence_ids") else "deny"
