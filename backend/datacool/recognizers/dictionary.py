"""Level 4 (business dictionary) and known-value propagation.

Both search a list of terms in folded text (case and accents ignored), on
word boundaries. Known-value propagation reuses every value already detected
in the project, so a name found once is found everywhere.
"""

import bisect
import re

from datacool.recognizers.fold import fold
from datacool.recognizers.interfaces import Span


class TermRecognizer:
    """Finds terms by exact lookup: each folded term (single spaces) is a key
    of a dictionary. At each possible start (not inside a word), only the
    substrings that end on a word boundary are looked up, up to the longest
    term. The cost depends on the text, not on the number of terms: a project
    with 100 000 known values is as fast per character as one with ten."""

    def __init__(self, terms: list[tuple[str, str]], *, name: str, confidence: float, min_length: int = 2,
                 capitalised_single_words: bool = False) -> None:
        self.name = name
        self.confidence = confidence
        # Propagated one-word values ("Claire", "Horizon") only match when
        # capitalised, so the adjective "claire" is not taken for a name.
        self.capitalised_single_words = capitalised_single_words
        cleaned = {(cat, " ".join(t.split())) for cat, t in terms if len(t.strip()) >= min_length}
        self._terms: dict[str, list[tuple[tuple[int, str, str], str, bool]]] = {}
        self._longest: dict[str, int] = {}  # per first two characters
        for cat, term in cleaned:
            folded = " ".join(fold(term).split())
            # Longest first, so "Aquitaine Industrie SAS" wins over "Aquitaine Industrie".
            # Ties broken by category then term: never by set order, which changes between processes.
            self._terms.setdefault(folded, []).append(((-len(term), cat, term), cat, " " not in term))
            head = folded[:2]
            self._longest[head] = max(self._longest.get(head, 0), len(folded))

    def analyze(self, text: str, language: str) -> list[Span]:
        if not self._terms:
            return []
        folded, origin = _single_spaced(fold(text))
        ends = [j for j in range(1, len(folded) + 1) if j == len(folded) or not _is_word(folded[j])]
        out = []
        for start in _STARTS.finditer(folded):
            i = start.start()
            longest = self._longest.get(folded[i:i + 2])
            if longest is None:
                continue
            found = []
            for j in ends[bisect.bisect_right(ends, i):bisect.bisect_right(ends, i + longest)]:
                found += [(order, category, single, j) for order, category, single in self._terms.get(folded[i:j], ())]
            begin = origin[i]
            for _, category, single, j in sorted(found):
                if not (single and self.capitalised_single_words and not text[begin].isupper()):
                    out.append(Span(begin, origin[j - 1] + 1, category, self.confidence, self.name))
        return out


# Possible term starts: a non-space character not preceded by a word character
# (same boundary as the former "(?<!\w)" of each term's expression).
_STARTS = re.compile(r"(?<!\w)\S")
_SPACES = re.compile(r"\s+")


def _is_word(c: str) -> bool:  # same as the regular expression \w on str
    return c.isalnum() or c == "_"


def _single_spaced(folded: str) -> tuple[str, list[int]]:
    """Whitespace runs reduced to one space, and the original offset of each
    character (plus the end), so a match maps back to the text."""
    parts, origin, last = [], [], 0
    for m in _SPACES.finditer(folded):
        parts.append(folded[last:m.start()] + " ")
        origin.extend(range(last, m.start() + 1))
        last = m.end()
    parts.append(folded[last:])
    origin.extend(range(last, len(folded) + 1))
    return "".join(parts), origin
