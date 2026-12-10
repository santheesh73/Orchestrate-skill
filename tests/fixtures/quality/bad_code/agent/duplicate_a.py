def normalize_tickets(rows: list[dict]) -> list[str]:
    cleaned = [row["text"].strip() for row in rows]
    lowered = [text.lower() for text in cleaned]
    filtered = [text for text in lowered if text]
    unique = sorted(set(filtered))
    trimmed = [text[:200] for text in unique]
    joined = [text.replace("  ", " ") for text in trimmed]
    return joined
