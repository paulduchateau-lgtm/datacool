"""Replacement text for one detected value."""

from dataclasses import dataclass

from datacool.transformations import amounts, dates, numbers

DELETED = "[supprimé]"


@dataclass(frozen=True)
class Replacement:
    text: str
    strategy: str  # token | range | delete | keep | shift


def render(category: str, value: str, transformation: str, *, pseudonym: str | None, secret: bool,
           shift_days: int, params: dict | None = None, fake: str | None = None) -> Replacement:
    if secret:
        return Replacement(DELETED, "delete")  # secrets are never kept nor mapped
    if transformation == "keep":
        return Replacement(value, "keep")
    if transformation == "delete":
        return Replacement(DELETED, "delete")
    if transformation == "range":
        if category == "MNT":
            return Replacement(amounts.to_range(value), "range")
        return Replacement(DELETED, "delete")
    if transformation == "shift":
        shifted = dates.shift(value, shift_days) if category == "DATE" else None
        return Replacement(shifted, "shift") if shifted else Replacement(DELETED, "delete")
    if transformation == "token" and pseudonym:
        return Replacement(pseudonym, "token")
    params = params or {}
    if transformation == "fake":
        return Replacement(fake, "fake") if fake else Replacement(DELETED, "delete")
    out = _numeric_or_date(category, value, transformation, params, shift_days)
    if out is not None:
        return Replacement(out, transformation)
    # Token expected but no entity: never leave the value in clear.
    return Replacement(DELETED, "delete")


def _numeric_or_date(category: str, value: str, transformation: str, params: dict, shift_days: int) -> str | None:
    """Column transformations (structured data). None: not applicable → deleted."""
    is_date = category == "DATE"
    if transformation == "round":
        return numbers.round_value(value, float(params.get("step", 1000)))
    if transformation == "scale":
        return numbers.scale(value, float(params.get("factor", 1)))
    if transformation == "shift" and not is_date and "offset" in params:
        return numbers.shift(value, float(params["offset"]))
    if transformation == "generalize":
        return dates.generalize(value, params.get("granularity", "month")) if is_date else numbers.generalize(value)
    return None
