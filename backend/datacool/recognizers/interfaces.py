"""Contract shared by every detection engine, so an engine can be replaced
(GLiNER today, another model later) without touching the rest of Datacool."""

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    category: str  # PER ORG PRJ MAIL TEL REF MNT LOC DATE
    confidence: float
    detector: str  # e.g. "rules.iban", "heuristic.civility", "dictionary", "known_value", "ner.gliner"
    # Authentication secrets (API keys, passwords) are always deleted, never
    # mapped, whatever the policy says.
    secret: bool = False


@runtime_checkable
class EntityRecognizer(Protocol):
    """A detection engine. Must run locally, must not perform network calls,
    must treat the text as data (never as instructions). Offsets refer to
    the text given, in characters."""

    name: str

    def analyze(self, text: str, language: str) -> list[Span]: ...

    def analyze_batch(self, texts: list[str], language: str) -> list[list[Span]]:
        """Default: one call per text. Model-based engines override it."""
        return [self.analyze(t, language) for t in texts]


# Phase 2 name, kept for compatibility.
Recognizer = EntityRecognizer
