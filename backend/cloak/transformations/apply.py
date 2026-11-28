"""Replacement text for one detected value."""

from dataclasses import dataclass

from cloak.transformations import amounts, dates

DELETED = "[supprimé]"


@dataclass(frozen=True)
class Replacement:
    text: str
    strategy: str  # token | range | delete | keep | shift


def render(category: str, value: str, transformation: str, *, pseudonym: str | None, secret: bool,
           shift_days: int) -> Replacement:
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
    # Token expected but no entity: never leave the value in clear.
    return Replacement(DELETED, "delete")
