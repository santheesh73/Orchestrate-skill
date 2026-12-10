def run_agent(row: str, tools: list, model: str, cap: int, budget: float, timeout: float) -> str:
    return f"{row}{tools}{model}{cap}{budget}{timeout}"
