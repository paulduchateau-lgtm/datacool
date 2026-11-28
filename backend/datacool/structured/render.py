"""Column-level details of the export rendering (fake values, factors)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.entity_resolution.models import Entity, EntityOccurrence
from datacool.entity_resolution.service import canonical, known_terms
from datacool.structured.detect import TEXT_ROLES
from datacool.structured.models import ColumnRule
from datacool.transformations.fake import split_person
from datacool.transformations.numbers import column_factor
from datacool.vault import mappings
from datacool.vault.service import ProjectKeys


def column_rule(session: Session, occ: EntityOccurrence, cache: dict) -> ColumnRule | None:
    """The rule of a structured cell, unless it is a text column (then each
    mention follows the project policy for its category)."""
    if not occ.column_rule_id:
        return None
    if occ.column_rule_id not in cache:
        cache[occ.column_rule_id] = session.get(ColumnRule, occ.column_rule_id)
    rule = cache[occ.column_rule_id]
    return None if rule is None or rule.role in TEXT_ROLES else rule


def fake_for(session: Session, keys: ProjectKeys, occ: EntityOccurrence, language: str) -> str:
    entity = session.get(Entity, occ.entity_id)
    while entity.merged_into_id:
        entity = session.get(Entity, entity.merged_into_id)
    taken = {v.casefold() for _, v in known_terms(session, keys, {entity.entity_type})}
    fake = mappings.fake_for(session, keys, entity, canonical(keys, entity), language, taken)
    return split_person(fake, occ.role) if entity.entity_type == "PER" else fake


def factor(session: Session, keys: ProjectKeys, occ: EntityOccurrence) -> float:
    return column_factor(keys.lookup, occ.column_rule_id or "")


__all__ = ["column_rule", "fake_for", "factor", "select"]
