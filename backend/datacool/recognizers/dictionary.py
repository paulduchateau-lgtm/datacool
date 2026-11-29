"""Level 4 (business dictionary) and known-value propagation.

Both search a list of terms in folded text (case and accents ignored), on
word boundaries. Known-value propagation reuses every value already detected
in the project, so a name found once is found everywhere.
"""

import re

from datacool.recognizers.fold import fold
from datacool.recognizers.interfaces import Span


class TermRecognizer:
    """Finds terms with an index on their first two characters: at each
    possible start (not inside a word), only the terms that can begin there
    are tried. Linear in the text for a given number of terms per key,
    instead of (terms × texts) with one regular expression per term."""

    def __init__(self, terms: list[tuple[str, str]], *, name: str, confidence: float, min_length: int = 2,
                 capitalised_single_words: bool = False) -> None:
        self.name = name
        self.confidence = confidence
        # Propagated one-word values ("Claire", "Horizon") only match when
        # capitalised, so the adjective "claire" is not taken for a name.
        self.capitalised_single_words = capitalised_single_words
        cleaned = {(cat, " ".join(t.split())) for cat, t in terms if len(t.strip()) >= min_length}
        self._index: dict[str, list[tuple[str, bool, re.Pattern[str]]]] = {}
        # Longest first, so "Aquitaine Industrie SAS" wins over "Aquitaine Industrie".
        # Ties broken by category then term: never by set order, which changes between processes.
        for cat, term in sorted(cleaned, key=lambda ct: (-len(ct[1]), ct[0], ct[1])):
            folded = fold(term)
            pattern = re.compile(r"\s+".join(re.escape(w) for w in folded.split()) + r"(?!\w)")
            self._index.setdefault(_key(folded, 0), []).append((cat, " " not in term, pattern))

    def analyze(self, text: str, language: str) -> list[Span]:
        if not self._index:
            return []
        folded = fold(text)
        out = []
        for start in _STARTS.finditer(folded):
            i = start.start()
            for category, single, pattern in self._index.get(_key(folded, i), ()):
                m = pattern.match(folded, i)
                if m and not (single and self.capitalised_single_words and not text[i].isupper()):
                    out.append(Span(i, m.end(), category, self.confidence, self.name))
        return out


# Possible term starts: a non-space character not preceded by a word character
# (same boundary as the former "(?<!\w)" of each term's expression).
_STARTS = re.compile(r"(?<!\w)\S")


def _key(text: str, i: int) -> str:
    return re.sub(r"\s", " ", text[i:i + 2])
