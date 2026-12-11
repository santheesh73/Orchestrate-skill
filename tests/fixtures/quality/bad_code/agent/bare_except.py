def load_amount(raw: str) -> int:
    try:
        return int(raw)
    except:
        return 0
