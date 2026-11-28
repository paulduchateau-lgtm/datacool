"""Heuristic recognizers for people, organisations, projects and places.

These are a stopgap for Level 2 (NER): they catch common French patterns
(civility + name, initial + name, known first name + name, legal forms,
"Projet X", postal addresses). Their recall has to be measured on the
annotated corpus before anyone relies on them.
"""

import re

from datacool.recognizers.interfaces import Span
from datacool.recognizers.lexicon import FIRST_NAMES, LEGAL_FORMS, ORG_NOUNS, SENTENCE_WORDS

_UP = "A-ZÀ-ÖØ-Ý"
_NAME = rf"[{_UP}][\w'’]+(?:-[{_UP}][\w'’]+)?"
_CAPS = rf"[{_UP}]{{2,}}(?:-[{_UP}]{{2,}})?"

_CIVILITY = re.compile(
    rf"\b(?:M\.|MM\.|Mme|Mlle|Monsieur|Madame|Mademoiselle|Maître|Me|Dr|Docteur|Pr|Professeur)\s+"
    rf"((?:[{_UP}]\.\s?)?(?:{_NAME}|{_CAPS})(?:\s+(?:{_NAME}|{_CAPS}))?)"
)
_INITIAL = re.compile(rf"(?<![\w.])(?!M\.)[{_UP}]\.\s?(?:{_NAME}|{_CAPS})\b")
# Lookahead so matches can overlap: in "Contact Karim Benali", "Contact Karim"
# must not consume "Karim".
_FIRST_LAST = re.compile(rf"\b(?=({_NAME})\s+((?:{_NAME}|{_CAPS})(?:\s+{_CAPS})?)\b)")
_LEGAL = re.compile(rf"\b((?:(?:{_NAME}|{_CAPS}|&)\s+){{0,3}}(?:{_NAME}|{_CAPS}))\s+(?:{LEGAL_FORMS})\b")
_ORG_AFTER = re.compile(rf"\b(?:{ORG_NOUNS})\s+(?:{_NAME}|{_CAPS})(?:\s+{_NAME})?", re.UNICODE)
_ORG_BEFORE = re.compile(rf"\b({_NAME}|{_CAPS})\s+(?:{ORG_NOUNS}|{ORG_NOUNS.upper()})(?!\w)")
_ORG_PREFIX = re.compile(rf"\b(?:société|cabinet|groupe|entreprise|fournisseur|client|prestataire)\s+"
                         rf"((?:{_NAME}|{_CAPS})(?:\s+(?:{_NAME}|{_CAPS}))?)")
_PROJECT = re.compile(rf"\b(?:[Pp]rojet|[Oo]pération|[Pp]rogramme|[Cc]hantier|[Cc]ode name)\s+([{_UP}][\w'’-]*)")
_ADDRESS = re.compile(
    r"\b\d{1,4}(?:\s?(?:bis|ter))?,?\s+(?:rue|avenue|av\.|boulevard|bd|place|chemin|allée|impasse|quai|route|cours)"
    rf"\s+[^,\n;]{{2,50}}?(?:,\s*\d{{5}}\s+[{_UP}][\w'’-]+(?:[ -][{_UP}][\w'’-]+)*)?(?=[,.;\n)]|$)"
)
_POSTCODE_CITY = re.compile(rf"\b\d{{5}}\s+[{_UP}][\w'’-]+(?:[ -][{_UP}][\w'’-]+)*")
_SITE = re.compile(rf"\b(?:site|usine|agence|entrepôt|siège|établissement) d[eu]\s+([{_UP}][\w'’-]+)")


class HeuristicRecognizer:
    name = "heuristics"

    def analyze(self, text: str, language: str) -> list[Span]:
        spans: list[Span] = []
        add = spans.append
        for m in _CIVILITY.finditer(text):
            add(Span(*m.span(1), "PER", 0.8, "heuristic.civility"))
        for m in _INITIAL.finditer(text):
            add(Span(*m.span(), "PER", 0.75, "heuristic.initial"))
        for m in _FIRST_LAST.finditer(text):
            if m.group(1) in FIRST_NAMES and m.group(2).split()[0] not in SENTENCE_WORDS:
                add(Span(m.start(1), m.end(2), "PER", 0.8, "heuristic.first_name"))
        for m in _LEGAL.finditer(text):
            start = _skip_sentence_words(text, m.start(1), m.end(1))
            if start is not None:
                add(Span(start, m.end(), "ORG", 0.85, "heuristic.legal_form"))
        for m in _ORG_AFTER.finditer(text):
            add(Span(*m.span(), "ORG", 0.7, "heuristic.org_noun"))
        for m in _ORG_BEFORE.finditer(text):
            if m.group(1) not in SENTENCE_WORDS:
                add(Span(*m.span(), "ORG", 0.7, "heuristic.org_noun"))
        for m in _ORG_PREFIX.finditer(text):
            add(Span(*m.span(1), "ORG", 0.65, "heuristic.org_prefix"))
        for m in _PROJECT.finditer(text):
            add(Span(*m.span(1), "PRJ", 0.75, "heuristic.project"))
        for m in _ADDRESS.finditer(text):
            add(Span(*m.span(), "LOC", 0.8, "heuristic.address"))
        for m in _POSTCODE_CITY.finditer(text):
            add(Span(*m.span(), "LOC", 0.7, "heuristic.postcode"))
        for m in _SITE.finditer(text):
            add(Span(*m.span(1), "LOC", 0.65, "heuristic.site"))
        return spans


def _skip_sentence_words(text: str, start: int, end: int) -> int | None:
    """Drop leading words capitalised only because they start a sentence."""
    words = list(re.finditer(r"\S+", text[start:end]))
    for w in words:
        if w.group() not in SENTENCE_WORDS:
            return start + w.start()
    return None
