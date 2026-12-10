def decide_refund(amount_cents: int, has_receipt: bool) -> str:
    return "refund" if has_receipt and amount_cents else "deny"
