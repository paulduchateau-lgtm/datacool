"""Length-preserving text folding: lower case, no accents, one character in,
one character out. Offsets found in folded text are valid in the original,
so accent and case variants match without losing positions."""

import unicodedata


def fold_char(c: str) -> str:
    base = unicodedata.normalize("NFD", c)[0].lower()
    return base if len(base) == 1 else c


def fold(text: str) -> str:
    return "".join(fold_char(c) for c in text)


def normalise_spaces(text: str) -> str:
    return " ".join(text.split())


def key(text: str) -> str:
    """Comparison key: folded, punctuation reduced, single spaces."""
    cleaned = "".join(c if c.isalnum() else " " for c in fold(text))
    return normalise_spaces(cleaned)
