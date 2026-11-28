"""Turn detected mentions into entities of the project registry.

Same resolution key → same entity (and same pseudonym), across all the
documents of the project. Partial forms get their own entity and a
suggestion; a person decides whether to attach them.
"""

from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from cloak.db import new_id
from cloak.entity_resolution.keys import is_abbreviation, person_candidates, person_form, resolution_key
from cloak.entity_resolution.models import Entity, EntityAlias, EntityOccurrence, EntitySuggestion
from cloak.recognizers.fold import normalise_spaces
from cloak.vault import mappings
from cloak.vault.service import ProjectKeys, Vault


def token_categories(rules: dict) -> set[str]:
    return {c for c, r in rules.items() if r.get("detect") and r.get("transformation") == "token"}


def canonical(keys: ProjectKeys, entity: Entity) -> str:
    return Vault.open(keys, entity.encrypted_canonical_value, kind="entity", object_id=entity.id, field="canonical")


def digest_for(keys: ProjectKeys, category: str, value: str) -> str:
    return Vault.digest(keys, f"{category}:{resolution_key(category, value)}")


def resolve(session: Session, keys: ProjectKeys, rules: dict, value_of: Callable[[EntityOccurrence], str]) -> int:
    project_id = keys.project_id
    categories = token_categories(rules)
    entities = session.scalars(select(Entity).where(Entity.project_id == project_id)).all()
    index = {e.canonical_lookup_digest: e for e in entities}
    aliases = dict(session.execute(
        select(EntityAlias.alias_lookup_digest, EntityAlias.entity_id).join(Entity)
        .where(Entity.project_id == project_id, EntityAlias.validation_status == "validated")).all())
    pending = session.scalars(select(EntityOccurrence).where(
        EntityOccurrence.project_id == project_id, EntityOccurrence.entity_id.is_(None),
        EntityOccurrence.secret.is_(False))).all()
    created = 0
    for occ in pending:
        if occ.category not in categories:
            continue
        value = normalise_spaces(value_of(occ))
        if not resolution_key(occ.category, value):
            continue
        digest = digest_for(keys, occ.category, value)
        entity = session.get(Entity, aliases[digest]) if digest in aliases else index.get(digest)
        if entity is None:
            entity = create_entity(session, keys, occ.category, value, digest, occ.confidence)
            index[digest] = entity
            created += 1
        occ.entity_id = entity.id
    session.flush()
    suggest(session, keys)
    return created


def create_entity(session: Session, keys: ProjectKeys, category: str, value: str, digest: str,
                  confidence: float | None) -> Entity:
    partial = category == "PER" and person_form(resolution_key("PER", value)).kind != "full"
    entity = Entity(id=new_id(), project_id=keys.project_id, entity_type=category, encrypted_canonical_value=b"",
                    canonical_lookup_digest=digest, confidence=confidence, partial=partial)
    entity.encrypted_canonical_value = Vault.seal(keys, value, kind="entity", object_id=entity.id, field="canonical")
    session.add(entity)
    session.flush()
    mappings.assign(session, keys, entity, value)
    return entity


def suggest(session: Session, keys: ProjectKeys) -> None:
    """Record possible links (initials, surname alone, abbreviations). Never merges."""
    live = session.scalars(select(Entity).where(Entity.project_id == keys.project_id,
                                                Entity.merged_into_id.is_(None))).all()
    keyed = {e.id: (e, resolution_key(e.entity_type, canonical(keys, e))) for e in live}
    existing = set(session.execute(select(EntitySuggestion.entity_id, EntitySuggestion.candidate_id)
                                   .where(EntitySuggestion.project_id == keys.project_id)).all())
    full_people = {eid: person_form(k) for eid, (e, k) in keyed.items() if e.entity_type == "PER" and not e.partial}
    pairs: list[tuple[str, str, str]] = []
    for eid, (e, k) in keyed.items():
        if e.entity_type == "PER" and e.partial:
            form = person_form(k)
            pairs += [(eid, cid, form.kind) for cid in person_candidates(form, full_people)]
        elif e.entity_type in ("ORG", "PRJ"):
            pairs += [(eid, oid, "abbreviation") for oid, (o, ok) in keyed.items()
                      if o.entity_type == e.entity_type and oid != eid and is_abbreviation(k, ok)]
    for entity_id, candidate_id, reason in pairs:
        if (entity_id, candidate_id) not in existing:
            session.add(EntitySuggestion(project_id=keys.project_id, entity_id=entity_id,
                                         candidate_id=candidate_id, reason=reason))
            existing.add((entity_id, candidate_id))
    session.flush()


def open_candidates(session: Session, entity_id: str) -> list[str]:
    return list(session.scalars(select(EntitySuggestion.candidate_id).where(
        EntitySuggestion.entity_id == entity_id, EntitySuggestion.status == "open")))
