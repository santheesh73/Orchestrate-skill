import json
import os


def cache_path(name: str) -> str:
    return os.path.join("cache", name)
