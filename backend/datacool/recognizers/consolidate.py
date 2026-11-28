"""Level 5: merge the results of every recognizer.

Overlaps are resolved greedily by tier, then confidence, then length:
checksum-validated identifiers and secrets first, then the user's
dictionary, then everything else (model, propagation, heuristics). A secret
flag is sticky: if any engine saw a secret, the kept span is one.
"""

from datacool.recognizers.heuristics import HeuristicRecognizer
from datacool.recognizers.interfaces import EntityRecognizer, Span
from datacool.recognizers.rules import RuleRecognizer

DEFAULT_RECOGNIZERS: tuple[EntityRecognizer, ...] = (RuleRecognizer(), HeuristicRecognizer())  # type: ignore[assignment]


# Structural patterns: unambiguous by shape, a model must not split them
# (found on the Nova set: GLiNER cut an e-mail into a person and a company).
STRUCTURAL = {"rules.email", "rules.phone_fr", "rules.phone_intl", "rules.ip", "rules.url", "rules.api_key",
              "rules.secret_assignment"}


def _tier(span: Span) -> int:
    if span.secret or span.detector in STRUCTURAL or (span.detector.startswith("rules.") and span.confidence >= 0.99):
        return 2
    if span.detector == "dictionary":
        return 1
    return 0


def consolidate(spans: list[Span]) -> list[Span]:
    ordered = sorted(spans, key=lambda s: (-_tier(s), -s.confidence, -(s.end - s.start), s.start))
    kept: list[Span] = []
    for span in ordered:
        if span.end <= span.start:
            continue
        overlapping = [k for k in kept if k.start < span.end and span.start < k.end]
        if not overlapping:
            kept.append(span)
        elif span.secret:
            for k in overlapping:
                if not k.secret:
                    kept[kept.index(k)] = Span(k.start, k.end, k.category, k.confidence, k.detector, True)
    return sorted(kept, key=lambda s: s.start)


def detect(text: str, language: str = "fr", extra: tuple[EntityRecognizer, ...] = (),
           precomputed: list[Span] | None = None) -> list[Span]:
    """``precomputed``: spans from a batch engine (NER) already run on this text."""
    spans: list[Span] = list(precomputed or [])
    for recognizer in (*DEFAULT_RECOGNIZERS, *extra):
        spans.extend(recognizer.analyze(text, language))
    return consolidate(spans)
