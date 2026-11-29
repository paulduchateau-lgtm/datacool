"""Resolution keys: which written forms are the same value for sure.

Only lossless normalisations are applied automatically (case, accents,
spacing, legal form, phone formatting). Anything that needs a judgment
(initials, surname alone, abbreviations) becomes a suggestion instead.
"""

import bisect
import re
from dataclasses import dataclass

from datacool.recognizers.fold import key as fold_key
from datacool.recognizers.lexicon import FIRST_NAMES

_CIVILITY = re.compile(r"^(m|mm|mme|mlle|monsieur|madame|mademoiselle|maitre|me|dr|docteur|pr|professeur)\s+")
_LEGAL = {"sas", "sarl", "sa", "sasu", "eurl", "sci", "snc", "scop", "scm", "selarl", "gie", "gmbh", "ltd", "llc", "inc"}
_PROJECT_WORDS = {"projet", "operation", "programme", "chantier", "code", "name"}
_FOLDED_FIRST_NAMES = {fold_key(n) for n in FIRST_NAMES}


def resolution_key(category: str, value: str) -> str:
    if category == "MAIL":
        return value.strip().lower()
    if category == "TEL":
        digits = re.sub(r"\D", "", value)
        if digits.startswith("0033"):
            digits = "0" + digits[4:]
        elif digits.startswith("33") and len(digits) == 11:
            digits = "0" + digits[2:]
        return digits
    if category == "REF":
        return re.sub(r"[^A-Za-z0-9]", "", value).upper()
    k = fold_key(value)
    if category == "PER":
        return _CIVILITY.sub("", k)
    if category == "ORG":
        return " ".join(t for t in k.split() if t not in _LEGAL)
    if category == "PRJ":
        return " ".join(t for t in k.split() if t not in _PROJECT_WORDS)
    return k


@dataclass(frozen=True)
class PersonForm:
    kind: str  # full | initial | surname | first_name
    first: str | None
    last: str | None


def person_form(key: str) -> PersonForm:
    tokens = key.split()
    if not tokens:
        return PersonForm("surname", None, None)
    if len(tokens) == 1:
        if tokens[0] in _FOLDED_FIRST_NAMES:
            return PersonForm("first_name", tokens[0], None)
        return PersonForm("surname", None, tokens[0])
    if len(tokens[0]) == 1:
        return PersonForm("initial", tokens[0], " ".join(tokens[1:]))
    return PersonForm("full", tokens[0], " ".join(tokens[1:]))


class PeopleIndex:
    """Full names indexed by surname and by first name, so each partial form
    is matched against its own bucket instead of every full name."""

    def __init__(self, full_people: dict[str, PersonForm]) -> None:
        self.by_last: dict[str | None, list[tuple[str, PersonForm]]] = {}
        self.by_first: dict[str | None, list[str]] = {}
        for entity_id, full in full_people.items():
            self.by_last.setdefault(full.last, []).append((entity_id, full))
            self.by_first.setdefault(full.first, []).append(entity_id)

    def candidates(self, form: PersonForm) -> list[str]:
        """Entity ids of full names a partial form could refer to."""
        if form.kind == "surname":
            return [entity_id for entity_id, _ in self.by_last.get(form.last, [])]
        if form.kind == "initial":
            return [entity_id for entity_id, full in self.by_last.get(form.last, [])
                    if full.first and full.first[0] == form.first]
        if form.kind == "first_name":
            return list(self.by_first.get(form.first, []))
        return []


class AbbreviationIndex:
    """Keys sorted by first word: an abbreviation's first word is a prefix of
    the long form's first word, so only that sorted range is compared."""

    def __init__(self, keyed: list[tuple[str, str]]) -> None:
        self.rows = sorted((k.split()[0], n, entity_id, k) for n, (entity_id, k) in enumerate(keyed) if k.split())
        self.firsts = [r[0] for r in self.rows]

    def candidates(self, entity_id: str, short: str) -> list[str]:
        words = short.split()
        if not words:
            return []
        lo = bisect.bisect_left(self.firsts, words[0])
        hi = bisect.bisect_left(self.firsts, words[0] + "\U0010ffff")
        hits = [(n, oid) for _, n, oid, k in self.rows[lo:hi] if oid != entity_id and is_abbreviation(short, k)]
        return [oid for _, oid in sorted(hits)]  # original order


def is_abbreviation(short: str, long: str) -> bool:
    """'aquitaine ind' abbreviates 'aquitaine industrie'; 'h' abbreviates 'horizon'."""
    a, b = short.split(), long.split()
    if not a or len(a) > len(b) or a == b:
        return False
    return all(y.startswith(x) for x, y in zip(a, b, strict=False))
