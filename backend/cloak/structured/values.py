"""Typing of cell values, shared by the connectors and the profiler."""

import re
from datetime import date, datetime

_NUMBER = re.compile(r"^-?(\d{1,3}([  .,]\d{3})+|\d+)([.,]\d+)?$")
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def text_of(value: object, infer_numbers: bool = True) -> tuple[str, str]:
    """(text, value_type) for a cell or JSON leaf. ``infer_numbers=False`` for
    typed sources (JSON): a string stays a string even if it holds digits."""
    if value is None:
        return "", "null"
    if isinstance(value, bool):
        return ("true" if value else "false"), "bool"
    if isinstance(value, int):
        return str(value), "number"
    if isinstance(value, float):
        return (str(int(value)) if value.is_integer() else repr(value)), "number"
    if isinstance(value, datetime):
        return (value.date().isoformat() if value.time() == datetime.min.time() else value.isoformat()), "date"
    if isinstance(value, date):
        return value.isoformat(), "date"
    text = str(value)
    if not text.strip():
        return text, "empty"
    return text, "number" if infer_numbers and _NUMBER.match(text.strip()) else "string"


def looks_like_formula(text: str) -> bool:
    """CSV/spreadsheet injection: a cell a spreadsheet would run as a formula."""
    return text.startswith(FORMULA_PREFIXES) and not _NUMBER.match(text.strip())
