"""Resolution keys: which written forms are the same value for sure.

Only lossless normalisations are applied automatically (case, accents,
spacing, legal form, phone formatting). Anything that needs a judgment
(initials, surname alone, abbreviations) becomes a suggestion instead.
"""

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


def person_candidates(form: PersonForm, full_people: dict[str, PersonForm]) -> list[str]:
    """Entity ids of full names a partial form could refer to."""
    out = []
    for entity_id, full in full_people.items():
        if form.kind == "surname" and full.last == form.last:
            out.append(entity_id)
        elif form.kind == "initial" and full.last == form.last and full.first and full.first[0] == form.first:
            out.append(entity_id)
        elif form.kind == "first_name" and full.first == form.first:
            out.append(entity_id)
    return out


def is_abbreviation(short: str, long: str) -> bool:
    """'aquitaine ind' abbreviates 'aquitaine industrie'; 'h' abbreviates 'horizon'."""
    a, b = short.split(), long.split()
    if not a or len(a) > len(b) or a == b:
        return False
    return all(y.startswith(x) for x, y in zip(a, b, strict=False))
