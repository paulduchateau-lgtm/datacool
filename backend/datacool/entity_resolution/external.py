"""Entities pushed by a client application, identified by its own ids.

The client is the source of truth for the entity (value, aliases); Datacool
for the pseudonym. Upsert is idempotent: the same (source, id) always gives
the same entity and pseudonym. Two different ids with the same value are
never merged (homonyms): the second gets its own pseudonym and the result
says so, since a text mention of that value cannot be attributed alone.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.db import new_id
from datacool.entity_resolution.models import Entity, EntityAlias, EntityExternalRef
from datacool.entity_resolution.service import Resolver, canonical, create_entity, digest_for
from datacool.policies.templates import CATEGORIES
from datacool.recognizers.fold import normalise_spaces
from datacool.vault import mappings
from datacool.vault.service import ProjectKeys, Vault


class ExternalError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass
class Upserted:
    entity_id: str
    pseudonym: str
    created: bool
    renamed: bool = False
    homonym_of: str | None = None
    aliases_added: int = 0
    alias_conflicts: int = 0


def _ref_digest(keys: ProjectKeys, source: str, external_id: str) -> str:
    return Vault.digest(keys, f"external:{source}:{external_id}")


def find_ref(session: Session, keys: ProjectKeys, source: str, external_id: str) -> EntityExternalRef | None:
    return session.scalars(select(EntityExternalRef).where(
        EntityExternalRef.project_id == keys.project_id, EntityExternalRef.source == source,
        EntityExternalRef.external_id_digest == _ref_digest(keys, source, external_id))).first()


def upsert(session: Session, keys: ProjectKeys, source: str, external_id: str, category: str, value: str,
           aliases: list[str]) -> Upserted:
    value = normalise_spaces(value)
    if category not in CATEGORIES or not 2 <= len(value) <= 200:
        raise ExternalError("validation_error")
    resolver = Resolver(session, keys)
    ref = find_ref(session, keys, source, external_id)
    result = Upserted(entity_id="", pseudonym="", created=ref is None)
    if ref is not None:
        entity = session.get(Entity, ref.entity_id)
        if entity.entity_type != category:
            raise ExternalError("category_mismatch")
        if canonical(keys, entity) != value:
            _rename(session, keys, resolver, entity, value)
            result.renamed = True
    else:
        known = resolver.find(category, value)
        taken = known is not None and session.scalar(select(EntityExternalRef.id).where(
            EntityExternalRef.entity_id == known.id, EntityExternalRef.source == source).limit(1))
        if known is not None and not taken:
            entity = known  # Datacool already knew this value: keep its pseudonym
        else:
            entity_id = new_id()
            digest = Vault.digest(keys, f"homonym:{entity_id}") if taken else digest_for(keys, category, value)
            entity = create_entity(session, keys, category, value, digest, 1.0)
            result.homonym_of = known.id if taken else None
        ref = EntityExternalRef(id=new_id(), project_id=keys.project_id, entity_id=entity.id, source=source,
                                external_id_digest=_ref_digest(keys, source, external_id), encrypted_external_id=b"")
        ref.encrypted_external_id = Vault.seal(keys, external_id, kind="external_ref", object_id=ref.id, field="id")
        session.add(ref)
    entity.review_status = "confirmed"
    for alias in {normalise_spaces(a) for a in aliases if 2 <= len(a.strip()) <= 200} - {value}:
        added = _alias(session, keys, resolver, entity, alias)
        result.aliases_added += added is True
        result.alias_conflicts += added is None
    session.flush()
    result.entity_id, result.pseudonym = entity.id, mappings.pseudonym_for(session, entity) or ""
    audit.record(session, "entity.external_upserted", project_id=keys.project_id, object_type="entity",
                 object_id=entity.id, source=source, created=result.created, renamed=result.renamed,
                 homonym=result.homonym_of is not None)
    session.commit()
    return result


def _rename(session: Session, keys: ProjectKeys, resolver: Resolver, entity: Entity, value: str) -> None:
    old = canonical(keys, entity)
    special = entity.canonical_lookup_digest != digest_for(keys, entity.entity_type, old)  # homonym digest
    entity.encrypted_canonical_value = Vault.seal(keys, value, kind="entity", object_id=entity.id, field="canonical")
    if not special:
        entity.canonical_lookup_digest = digest_for(keys, entity.entity_type, value)
    mappings.revalue(session, keys, entity, value)
    _alias(session, keys, resolver, entity, old)  # the old form still resolves to this entity


def _alias(session: Session, keys: ProjectKeys, resolver: Resolver, entity: Entity, alias: str) -> bool | None:
    """True: added. False: already there. None: conflict (value of another entity)."""
    digest = digest_for(keys, entity.entity_type, alias)
    owner = resolver.find(entity.entity_type, alias)
    if owner is not None and owner.id != entity.id:
        return None
    if session.scalar(select(EntityAlias.id).where(EntityAlias.entity_id == entity.id,
                                                   EntityAlias.alias_lookup_digest == digest).limit(1)):
        return False
    row = EntityAlias(id=new_id(), entity_id=entity.id, encrypted_alias_value=b"", alias_lookup_digest=digest,
                      validation_status="validated")
    row.encrypted_alias_value = Vault.seal(keys, alias, kind="alias", object_id=row.id, field="value")
    session.add(row)
    resolver.aliases[digest] = entity.id
    return True


def detach(session: Session, keys: ProjectKeys, source: str, external_id: str) -> None:
    """The client deleted its entity: the link goes, the pseudonym stays
    restorable for past transmissions."""
    ref = find_ref(session, keys, source, external_id)
    if ref is None:
        raise ExternalError("entity_not_found")
    entity_id = ref.entity_id
    session.delete(ref)
    audit.record(session, "entity.external_detached", project_id=keys.project_id, object_type="entity",
                 object_id=entity_id, source=source)
    session.commit()
