"""People identified by a row key (employee number...) in structured files.

Same key → same person in every file of the project. Same name, different
keys → different people (homonyms), never merged. Built on the external
reference table (source "row-key"), like entities pushed by a client.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.db import new_id
from datacool.entity_resolution.models import Entity, EntityExternalRef
from datacool.entity_resolution.service import Resolver, create_entity, digest_for
from datacool.vault.service import ProjectKeys, Vault

SOURCE = "row-key"


def keyed_entity(session: Session, keys: ProjectKeys, resolver: Resolver, category: str, value: str,
                 row_key: str) -> Entity:
    ref_digest = Vault.digest(keys, f"external:{SOURCE}:{row_key}")
    ref = session.scalars(select(EntityExternalRef).where(
        EntityExternalRef.project_id == keys.project_id, EntityExternalRef.source == SOURCE,
        EntityExternalRef.external_id_digest == ref_digest)).first()
    if ref is not None:
        return session.get(Entity, ref.entity_id)
    known = resolver.find(category, value)
    taken = known is not None and session.scalar(select(EntityExternalRef.id).where(
        EntityExternalRef.entity_id == known.id, EntityExternalRef.source == SOURCE).limit(1))
    if known is not None and not taken:
        entity = known
    else:
        entity_id = new_id()
        digest = Vault.digest(keys, f"homonym:{entity_id}") if taken else digest_for(keys, category, value)
        entity = create_entity(session, keys, category, value, digest, 1.0)
        if not taken:
            resolver.index[digest] = entity
    ref = EntityExternalRef(id=new_id(), project_id=keys.project_id, entity_id=entity.id, source=SOURCE,
                            external_id_digest=ref_digest, encrypted_external_id=b"")
    ref.encrypted_external_id = Vault.seal(keys, row_key, kind="external_ref", object_id=ref.id, field="id")
    session.add(ref)
    session.flush()
    return entity
