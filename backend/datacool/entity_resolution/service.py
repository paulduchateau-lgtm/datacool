"""Turn detected mentions into entities of the project registry.

Same resolution key → same entity (and same pseudonym), across all the
documents of the project. Partial forms get their own entity and a
suggestion; a person decides whether to attach them.
"""

from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.db import new_id
from datacool.entity_resolution.keys import AbbreviationIndex, PeopleIndex, person_form, resolution_key
from datacool.entity_resolution.models import Entity, EntityAlias, EntityOccurrence, EntitySuggestion
from datacool.recognizers.fold import normalise_spaces
from datacool.vault import mappings
from datacool.vault.service import ProjectKeys, Vault


def token_categories(rules: dict) -> set[str]:
    return {c for c, r in rules.items() if r.get("detect") and r.get("transformation") == "token"}


def canonical(keys: ProjectKeys, entity: Entity) -> str:
    return Vault.open(keys, entity.encrypted_canonical_value, kind="entity", object_id=entity.id, field="canonical")


def digest_for(keys: ProjectKeys, category: str, value: str) -> str:
    return Vault.digest(keys, f"{category}:{resolution_key(category, value)}")


class Resolver:
    """Finds or creates the entity of a value, project-wide. Used for
    document occurrences and for text transmissions alike, so a person gets
    the same pseudonym wherever they appear."""

    def __init__(self, session: Session, keys: ProjectKeys) -> None:
        self.session, self.keys, self.created = session, keys, 0
        entities = session.scalars(select(Entity).where(Entity.project_id == keys.project_id)).all()
        self.index = {e.canonical_lookup_digest: e for e in entities}
        self.taken = mappings.taken_pseudonyms(session, keys.project_id)
        self.aliases = dict(session.execute(
            select(EntityAlias.alias_lookup_digest, EntityAlias.entity_id).join(Entity)
            .where(Entity.project_id == keys.project_id, EntityAlias.validation_status == "validated")).all())

    def find(self, category: str, raw_value: str) -> Entity | None:
        """Existing entity for a value (validated aliases first), or None."""
        value = normalise_spaces(raw_value)
        if not resolution_key(category, value):
            return None
        digest = digest_for(self.keys, category, value)
        return self.session.get(Entity, self.aliases[digest]) if digest in self.aliases else self.index.get(digest)

    def entity_for(self, category: str, raw_value: str, confidence: float | None) -> Entity | None:
        value = normalise_spaces(raw_value)
        if not resolution_key(category, value):
            return None
        digest = digest_for(self.keys, category, value)
        entity = self.session.get(Entity, self.aliases[digest]) if digest in self.aliases else self.index.get(digest)
        if entity is None:
            entity = create_entity(self.session, self.keys, category, value, digest, confidence, self.taken)
            self.index[digest] = entity
            self.created += 1
        return entity


def resolve(session: Session, keys: ProjectKeys, rules: dict, value_of: Callable[[EntityOccurrence], str]) -> int:
    categories = token_categories(rules)
    resolver = Resolver(session, keys)
    pending = session.scalars(select(EntityOccurrence).where(
        EntityOccurrence.project_id == keys.project_id, EntityOccurrence.entity_id.is_(None),
        EntityOccurrence.secret.is_(False))).all()
    from datacool.structured.rules import reversible_categories

    structured_categories = categories | reversible_categories(session, keys.project_id)
    for occ in pending:
        if occ.category not in (structured_categories if occ.column_rule_id else categories):
            continue
        value = value_of(occ)
        if occ.encrypted_resolution_value:  # composite identity ("Prénom Nom")
            value = Vault.open(keys, occ.encrypted_resolution_value, kind="occurrence", object_id=occ.id,
                               field="resolution_value")
        if occ.encrypted_row_key:
            from datacool.structured.identity import keyed_entity

            row_key = Vault.open(keys, occ.encrypted_row_key, kind="occurrence", object_id=occ.id, field="row_key")
            entity = keyed_entity(session, keys, resolver, occ.category, value, row_key)
        else:
            entity = resolver.entity_for(occ.category, value, occ.confidence)
        if entity is not None:
            occ.entity_id = entity.id
    session.flush()
    suggest(session, keys)
    return resolver.created


def create_entity(session: Session, keys: ProjectKeys, category: str, value: str, digest: str,
                  confidence: float | None, taken: set[str] | None = None) -> Entity:
    """``taken``: preloaded pseudonyms (batch creation, no flush per entity)."""
    partial = category == "PER" and person_form(resolution_key("PER", value)).kind != "full"
    entity = Entity(id=new_id(), project_id=keys.project_id, entity_type=category, encrypted_canonical_value=b"",
                    canonical_lookup_digest=digest, confidence=confidence, partial=partial)
    entity.encrypted_canonical_value = Vault.seal(keys, value, kind="entity", object_id=entity.id, field="canonical")
    session.add(entity)
    if taken is None:
        session.flush()
    mappings.assign(session, keys, entity, value, new=True, taken=taken)
    return entity


def suggest(session: Session, keys: ProjectKeys) -> None:
    """Record possible links (initials, surname alone, abbreviations). Never merges."""
    live = session.scalars(select(Entity).where(Entity.project_id == keys.project_id,
                                                Entity.merged_into_id.is_(None))).all()
    keyed = {e.id: (e, resolution_key(e.entity_type, canonical(keys, e))) for e in live}
    existing = set(session.execute(select(EntitySuggestion.entity_id, EntitySuggestion.candidate_id)
                                   .where(EntitySuggestion.project_id == keys.project_id)).all())
    people = PeopleIndex({eid: person_form(k) for eid, (e, k) in keyed.items()
                          if e.entity_type == "PER" and not e.partial})
    named = {t: AbbreviationIndex([(eid, k) for eid, (e, k) in keyed.items() if e.entity_type == t])
             for t in ("ORG", "PRJ")}
    pairs: list[tuple[str, str, str]] = []
    for eid, (e, k) in keyed.items():
        if e.entity_type == "PER" and e.partial:
            form = person_form(k)
            pairs += [(eid, cid, form.kind) for cid in people.candidates(form)]
        elif e.entity_type in named:
            pairs += [(eid, oid, "abbreviation") for oid in named[e.entity_type].candidates(eid, k)]
    for entity_id, candidate_id, reason in pairs:
        if (entity_id, candidate_id) not in existing:
            session.add(EntitySuggestion(project_id=keys.project_id, entity_id=entity_id,
                                         candidate_id=candidate_id, reason=reason))
            existing.add((entity_id, candidate_id))
    session.flush()


def open_candidates(session: Session, entity_id: str) -> list[str]:
    return list(session.scalars(select(EntitySuggestion.candidate_id).where(
        EntitySuggestion.entity_id == entity_id, EntitySuggestion.status == "open")))


def known_terms(session: Session, keys: ProjectKeys, categories: set[str]) -> list[tuple[str, str]]:
    """Values the project already knows, to search in new texts: entity
    values and validated aliases (including those pushed by a client)."""
    entities = session.scalars(select(Entity).where(Entity.project_id == keys.project_id,
                                                    Entity.entity_type.in_(categories))).all()
    terms = {(e.entity_type, canonical(keys, e)) for e in entities}
    by_id = {e.id: e for e in entities}
    for alias in session.scalars(select(EntityAlias).where(EntityAlias.entity_id.in_(list(by_id)),
                                                           EntityAlias.validation_status == "validated")):
        value = Vault.open(keys, alias.encrypted_alias_value, kind="alias", object_id=alias.id, field="value")
        terms.add((by_id[alias.entity_id].entity_type, value))
    return sorted(terms)

