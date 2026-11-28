"""Level 4 (business dictionary) and known-value propagation.

Both search a list of terms in folded text (case and accents ignored), on
word boundaries. Known-value propagation reuses every value already detected
in the project, so a name found once is found everywhere.
"""

import re

from datacool.recognizers.fold import fold
from datacool.recognizers.interfaces import Span


class TermRecognizer:
    def __init__(self, terms: list[tuple[str, str]], *, name: str, confidence: float, min_length: int = 2,
                 capitalised_single_words: bool = False) -> None:
        self.name = name
        self.confidence = confidence
        # Propagated one-word values ("Claire", "Horizon") only match when
        # capitalised, so the adjective "claire" is not taken for a name.
        self.capitalised_single_words = capitalised_single_words
        # Longest first, so "Aquitaine Industrie SAS" wins over "Aquitaine Industrie".
        cleaned = {(cat, " ".join(t.split())) for cat, t in terms if len(t.strip()) >= min_length}
        self._patterns = [
            (cat, " " not in term,
             re.compile(r"(?<!\w)" + r"\s+".join(re.escape(fold(w)) for w in term.split()) + r"(?!\w)"))
            for cat, term in sorted(cleaned, key=lambda ct: -len(ct[1]))
        ]

    def analyze(self, text: str, language: str) -> list[Span]:
        folded = fold(text)
        return [
            Span(m.start(), m.end(), category, self.confidence, self.name)
            for category, single, pattern in self._patterns
            for m in pattern.finditer(folded)
            if not (single and self.capitalised_single_words and not text[m.start()].isupper())
        ]
