from abc import ABC, abstractmethod


class ToolFactory(ABC):
    @abstractmethod
    def create(self) -> str: ...


class SearchToolFactory(ToolFactory):
    def create(self) -> str:
        return "search"


class Classifier:
    def classify(self, text: str) -> str:
        return text.lower()


def classify_text(text: str) -> str:
    return Classifier().classify(text)


def search(query: str, limit: int) -> list[str]:
    return run_search(query, limit)


def run_search(query: str, limit: int) -> list[str]:
    return [query] * limit
