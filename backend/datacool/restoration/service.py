"""Deterministic restoration against one mapping version.

Exact pseudonyms are replaced. Everything else is reported, never guessed:
unknown or altered pseudonyms, pseudonyms of another project or created
after the export, generalised amounts and deleted values. Shifted dates are
shifted back and flagged for checking.
"""

import re
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from datacool.recognizers.rules import RULES
from datacool.transformations import dates
from datacool.transformations.amounts import RANGE_RE
from datacool.transformations.apply import DELETED
from datacool.vault import mappings
from datacool.vault.service import ProjectKeys

_ALTERED = re.compile(rf"\[{{0,2}}\s*({mappings.CATEGORIES})\s*[_\- ]?\s*([0-9A-Fa-f]{{6}})\s*\]{{0,2}}", re.I)
_DATE = next(p for cat, _, p, _, _ in RULES if cat == "DATE")


@dataclass
class Issue:
    code: str  # unknown_token | altered_token | other_project_token | token_after_export
    #            non_restorable_amount | deleted_value | date_unshifted | fake_value_restored
    start: int
    end: int
    token: str | None = None
    suggestion: str | None = None


@dataclass
class Restored:
    text: str
    replaced: int = 0
    issues: list[Issue] = field(default_factory=list)


def restore_text(session: Session, keys: ProjectKeys, text: str, version: int, *, shift_days: int | None,
                 accept_altered: bool = False) -> Restored:
    result = Restored(text="")
    text = _restore_fakes(session, keys, text, version, result)
    out, cursor, cache = [], 0, {}

    def value_of(token: str) -> tuple[str | None, str]:
        if token not in cache:
            cache[token] = mappings.lookup(session, keys, token, version)
        return cache[token]

    for m in _ALTERED.finditer(text):
        token = f"[[{m.group(1).upper()}_{m.group(2).upper()}]]"
        exact = m.group() == token
        value, status = value_of(token)
        if status == "unknown":
            code = "other_project_token" if mappings.belongs_to_other_project(session, keys.project_id, token) else "unknown_token"
            if exact or code == "other_project_token":
                result.issues.append(Issue(code, m.start(), m.end(), m.group()))
            continue
        if status == "after_version":
            result.issues.append(Issue("token_after_export", m.start(), m.end(), m.group()))
            continue
        if not exact:
            result.issues.append(Issue("altered_token", m.start(), m.end(), m.group(), suggestion=token))
            if not accept_altered:
                continue
        out += [text[cursor:m.start()], value or ""]
        cursor = m.end()
        result.replaced += 1
    out.append(text[cursor:])
    restored = "".join(out)
    for m in RANGE_RE.finditer(restored):
        result.issues.append(Issue("non_restorable_amount", m.start(), m.end()))
    for m in re.finditer(re.escape(DELETED), restored):
        result.issues.append(Issue("deleted_value", m.start(), m.end()))
    if shift_days:
        restored = _unshift_dates(restored, shift_days, result)
    result.text = restored
    return result


def _unshift_dates(text: str, shift_days: int, result: Restored) -> str:
    parts, cursor = [], 0
    for m in _DATE.finditer(text):
        original = dates.shift(m.group(), -shift_days)
        if original:
            parts += [text[cursor:m.start()], original]
            cursor = m.end()
            result.issues.append(Issue("date_unshifted", m.start(), m.end()))
    parts.append(text[cursor:])
    return "".join(parts)


def _restore_fakes(session: Session, keys: ProjectKeys, text: str, version: int, result: Restored) -> str:
    """Fictitious values written by an export (structured data) are restored
    when they appear exactly. Flagged: an answer could quote a fictitious
    value for another reason."""
    fakes = mappings.fake_values(session, keys, version)
    if not fakes:
        return text
    pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(f) for f in sorted(fakes, key=len, reverse=True)) + r")(?!\w)")
    parts, cursor = [], 0
    for m in pattern.finditer(text):
        parts += [text[cursor:m.start()], fakes[m.group(1)]]
        cursor = m.end()
        result.replaced += 1
        result.issues.append(Issue("fake_value_restored", m.start(), m.end(), m.group(1)))
    parts.append(text[cursor:])
    return "".join(parts)
