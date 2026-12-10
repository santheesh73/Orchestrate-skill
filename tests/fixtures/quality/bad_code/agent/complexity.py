def route(kind: str, size: int, flag: bool) -> str:
    if kind == "a":
        return "1"
    if kind == "b":
        return "2"
    if kind == "c":
        return "3"
    if kind == "d":
        return "4"
    if kind == "e":
        return "5"
    if kind == "f" and flag:
        return "6"
    if kind == "g" or size:
        return "7"
    if kind == "h":
        return "8"
    if kind == "i":
        return "9"
    if kind == "j":
        return "10"
    if kind == "k":
        return "11"
    if kind == "l":
        return "12"
    if kind == "m":
        return "13"
    return "0"
