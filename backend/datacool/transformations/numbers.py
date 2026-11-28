"""Numeric transformations for structured data. None is reversible: the
restoration says so instead of guessing (spec 5.5 C)."""

import hmac
import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

# Shown to the person when choosing a transformation (spec: "indiquer son impact").
IMPACT = {
    "keep": "Valeur exacte transmise : aucune protection.",
    "round": "Ordres de grandeur et tendances conservés ; valeurs exactes perdues.",
    "scale": "Proportions, classements et évolutions relatives conservés ; montants absolus faux.",
    "shift": "Écarts entre valeurs conservés ; niveaux absolus faux.",
    "range": "Seule la tranche est transmise : comparaisons grossières seulement.",
    "generalize": "Seul l'ordre de grandeur est transmis.",
    "delete": "Aucune information transmise.",
}
_CLEAN = re.compile(r"[  ]")


def parse(text: str) -> Decimal | None:
    t = _CLEAN.sub("", text.strip()).replace("€", "").replace("EUR", "")
    if t.count(",") == 1 and t.count(".") >= 1:  # 1.234,56
        t = t.replace(".", "").replace(",", ".")
    elif t.count(",") == 1:
        t = t.replace(",", ".")
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def _out(value: Decimal, like: str) -> str:
    decimals = len(like.split(",")[-1]) if "," in like else (len(like.split(".")[-1]) if "." in like else 0)
    q = Decimal(1).scaleb(-decimals) if decimals else Decimal(1)
    s = str(value.quantize(q, rounding=ROUND_HALF_UP))
    return s.replace(".", ",") if "," in like and "." not in like else s


def round_value(text: str, step: float) -> str | None:
    v = parse(text)
    if v is None or step <= 0:
        return None
    s = Decimal(str(step))
    return _out((v / s).quantize(Decimal(1), rounding=ROUND_HALF_UP) * s, text)


def scale(text: str, factor: float) -> str | None:
    v = parse(text)
    return None if v is None else _out(v * Decimal(str(factor)), text)


def shift(text: str, offset: float) -> str | None:
    v = parse(text)
    return None if v is None else _out(v + Decimal(str(offset)), text)


def generalize(text: str) -> str | None:
    """Order of magnitude: 48 200 → "10 000 à 100 000"."""
    v = parse(text)
    if v is None:
        return None
    if v == 0:
        return "0"
    exponent = len(str(int(abs(v)))) - 1 if abs(v) >= 1 else 0
    low = 10 ** exponent
    sign = "-" if v < 0 else ""
    return f"{sign}{low:,} à {sign}{low * 10:,}".replace(",", " ")


def column_factor(lookup_key: bytes, column_id: str) -> float:
    """Secret, stable factor in [0.75, 1.25] for a column, when none is given."""
    raw = int.from_bytes(hmac.digest(lookup_key, f"datacool:scale:{column_id}".encode(), "sha256")[:4], "big")
    return round(0.75 + (raw % 5001) / 10000, 4)
