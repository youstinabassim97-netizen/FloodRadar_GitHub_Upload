"""Adapter interface. Every news source implements fetch() and returns Item dicts."""
from abc import ABC, abstractmethod


class SourceAdapter(ABC):
    name = "base"
    enabled = True

    @abstractmethod
    def fetch(self) -> list[dict]:
        """Return a list of {source, title, url, published, summary, lang}."""
