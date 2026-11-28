"""Contract shared by every detection engine, so engines can be swapped
without touching the rest of the product. No implementation yet (Phase 3)."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    category: str  # PER ORG PRJ MAIL TEL REF MNT LOC DATE
    confidence: float
    detector: str  # e.g. "rules.iban", "presidio", "gliner", "dictionary", "llm.local"


class Recognizer(Protocol):
    name: str
    languages: tuple[str, ...]

    def analyze(self, text: str, language: str) -> list[Span]:
        """Must run locally, must not perform network calls, must treat the
        text as data (never as instructions)."""
        ...
