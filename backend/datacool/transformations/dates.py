"""Consistent date shifting: every date of a project moves by the same number
of days, so durations and order are preserved. The offset is derived from
the project lookup key (never stored, never derived from the dates)."""

import hmac
import re
from datetime import date, timedelta

MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
          "novembre", "décembre"]
_FOLDED = {m.replace("é", "e").replace("û", "u"): i + 1 for i, m in enumerate(MONTHS)}
_TEXT = re.compile(r"(?i)^(\d{1,2})(?:er)?\s+([a-zéû]+)(?:\s+(\d{4}))?$")
_MONTH_YEAR = re.compile(r"(?i)^([a-zéû]+)\s+(\d{4})$")
_SLASH = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$")
_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(T[\d:.]+)?$")


def offset_days(lookup_key: bytes) -> int:
    raw = int.from_bytes(hmac.digest(lookup_key, b"datacool:date-shift", "sha256")[:4], "big")
    days = 30 + raw % 336  # 30..365
    return days if raw & 1 else -days


def shift(value: str, days: int) -> str | None:
    """Shifted date in the same written format, or None if unparseable."""
    v = value.strip()
    if m := _ISO.match(v):
        if not _ok(m):
            return None
        return (_d(int(m[1]), int(m[2]), int(m[3])) + timedelta(days)).isoformat() + (m[4] or "")
    if m := _SLASH.match(v):
        year = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
        d = _safe(year, int(m[2]), int(m[1]))
        return (d + timedelta(days)).strftime("%d/%m/%Y" if len(m[3]) == 4 else "%d/%m/%y") if d else None
    if m := _TEXT.match(v):
        month = _FOLDED.get(m[2].lower().replace("é", "e").replace("û", "u"))
        d = _safe(int(m[3] or 2000), month or 0, int(m[1]))
        if d is None:
            return None
        s = d + timedelta(days)
        return f"{s.day} {MONTHS[s.month - 1]}" + (f" {s.year}" if m[3] else "")
    if m := _MONTH_YEAR.match(v):
        month = _FOLDED.get(m[1].lower().replace("é", "e").replace("û", "u"))
        d = _safe(int(m[2]), month or 0, 15)
        return f"{MONTHS[(d + timedelta(days)).month - 1]} {(d + timedelta(days)).year}" if d else None
    return None


def _ok(m: re.Match[str]) -> bool:
    return _safe(int(m[1]), int(m[2]), int(m[3])) is not None


def _d(y: int, mo: int, d: int) -> date:
    return date(y, mo, d)


def _safe(y: int, mo: int, d: int) -> date | None:
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def generalize(value: str, granularity: str = "month") -> str | None:
    """Keep only the month ("03/2014") or the year ("2014")."""
    v = value.strip()
    found = None
    if m := _ISO.match(v):
        found = (int(m[1]), int(m[2]))
    elif m := _SLASH.match(v):
        found = (int(m[3]) + (2000 if len(m[3]) == 2 else 0), int(m[2]))
    elif m := _TEXT.match(v):
        month = _FOLDED.get(m[2].lower().replace("é", "e").replace("û", "u"))
        found = (int(m[3]), month) if m[3] and month else None
    elif m := _MONTH_YEAR.match(v):
        month = _FOLDED.get(m[1].lower().replace("é", "e").replace("û", "u"))
        found = (int(m[2]), month) if month else None
    if not found:
        return None
    year, month = found
    return str(year) if granularity == "year" else f"{month:02d}/{year}"
