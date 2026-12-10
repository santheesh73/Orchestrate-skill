def collect_ids(groups: list[list[dict]]) -> list[str]:
    found = []
    for group in groups:
        if group:
            for record in group:
                if record:
                    if "id" in record:
                        found.append(record["id"])
    return found
