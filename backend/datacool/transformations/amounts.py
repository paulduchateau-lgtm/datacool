"""Amount generalisation into ranges. Not reversible: the exact amount is lost
on purpose, and restoration says so instead of guessing."""

import re

BOUNDS = [0, 1e3, 1e4, 5e4, 1e5, 5e5, 1e6, 5e6, 1e7, 5e7, 1e8, 5e8, 1e9, 1e10]
_UNITS = {"k€": 1e3, "K€": 1e3, "M€": 1e6, "Md€": 1e9}
RANGE_MARK = "[montant : "
RANGE_RE = re.compile(r"\[montant : [^\]]{1,40}\]")


def parse(value: str) -> float | None:
    """Amount with optional unit (k€, M€, Md€). "120000", "312450.00",
    "312 450 €", "1,24 M€ HT" all parse; the number is read by
    ``numbers.parse`` (separators, decimal comma or point)."""
    from datacool.transformations.numbers import parse as parse_number

    m = re.match(r"\s*([\d  .,]*\d)\s?(k€|K€|M€|Md€)?", value)
    if not m:
        return None
    number = parse_number(m.group(1))
    return None if number is None else float(number) * _UNITS.get(m.group(2) or "", 1)


def fmt(amount: float) -> str:
    for limit, unit in ((1e9, "Md€"), (1e6, "M€"), (1e3, "k€")):
        if amount >= limit:
            return f"{amount / limit:g} {unit}"
    return f"{amount:g} €"


def to_range(value: str) -> str:
    amount = parse(value)
    if amount is None:
        return RANGE_MARK + "non précisé]"
    for low, high in zip(BOUNDS, BOUNDS[1:], strict=False):
        if low <= amount < high:
            return f"{RANGE_MARK}entre {fmt(low)} et {fmt(high)}]"
    return f"{RANGE_MARK}plus de {fmt(BOUNDS[-1])}]"
