"""Level 2: GLiNER named-entity recognition.

Long texts are cut into overlapping word windows; offsets are mapped back to
the original text, and duplicates from the overlap are merged (best score).
The labels sent to the model come from the project policy, so business
categories ("client", "site industriel"...) can be added per project.
"""

import re
from dataclasses import dataclass

from datacool.recognizers.interfaces import EntityRecognizer, Span

# The model sees at most 384 tokens; French words average ~1.5 tokens.
WINDOW_WORDS = 180
OVERLAP_WORDS = 40
DEFAULT_THRESHOLD = 0.5
DEFAULT_LABELS = {"person": "PER", "organization": "ORG", "project": "PRJ"}


@dataclass(frozen=True)
class Window:
    start: int  # character offset in the original text
    text: str


def windows(text: str, size: int = WINDOW_WORDS, overlap: int = OVERLAP_WORDS) -> list[Window]:
    words = [m.span() for m in re.finditer(r"\S+", text)]
    if len(words) <= size:
        return [Window(0, text)] if words else []
    out, i = [], 0
    while i < len(words):
        chunk = words[i:i + size]
        out.append(Window(chunk[0][0], text[chunk[0][0]:chunk[-1][1]]))
        if i + size >= len(words):
            break
        i += size - overlap
    return out


class GlinerRecognizer(EntityRecognizer):
    def __init__(self, model, model_name: str, labels: dict[str, str] | None = None,  # type: ignore[no-untyped-def]
                 threshold: float = DEFAULT_THRESHOLD) -> None:
        self.model = model
        self.name = f"ner.{model_name}"[:32]
        self.labels = labels or DEFAULT_LABELS
        self.threshold = threshold

    def analyze(self, text: str, language: str) -> list[Span]:
        return self.analyze_batch([text], language)[0]

    def analyze_batch(self, texts: list[str], language: str) -> list[list[Span]]:
        jobs = [(n, w) for n, t in enumerate(texts) for w in windows(t)]
        results: list[dict[tuple[int, int, str], Span]] = [{} for _ in texts]
        if not jobs:
            return [[] for _ in texts]
        # ``model`` is the engine of the child process (serialised there) or, in
        # benchmarks, anything with GLiNER's ``inference`` signature.
        predictions = self.model.inference([w.text for _, w in jobs], list(self.labels),
                                           threshold=self.threshold, flat_ner=True, batch_size=8)
        for (n, window), entities in zip(jobs, predictions, strict=True):
            for e in entities:
                category = self.labels.get(e["label"])
                if category is None:
                    continue
                span = Span(window.start + e["start"], window.start + e["end"], category,
                            round(float(e["score"]), 3), self.name)
                key = (span.start, span.end, category)
                if key not in results[n] or results[n][key].confidence < span.confidence:
                    results[n][key] = span
        return [sorted(r.values(), key=lambda s: s.start) for r in results]
