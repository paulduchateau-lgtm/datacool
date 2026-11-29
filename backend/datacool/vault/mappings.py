"""Pseudonyms and versioned mappings.

Pseudonyms are random (never derived from the value), unique per project,
and formatted ``[[PER_7F2A91]]``. Mapping rows are append-only: an export
records the mapping version it used, then the version is bumped, so later
corrections never alter what an old export restores to.
"""

import re
import secrets

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from datacool.db import new_id
from datacool.entity_resolution.models import Entity
from datacool.vault.models import Mapping, MappingVersion
from datacool.vault.service import ProjectKeys, Vault

CATEGORIES = "PER|ORG|PRJ|MAIL|TEL|REF|MNT|LOC|DATE"
TOKEN_RE = re.compile(rf"\[\[({CATEGORIES})_([0-9A-F]{{6}})\]\]")
HEX_LEN = 6


def current_version(session: Session, project_id: str) -> int:
    version = session.scalar(select(func.max(MappingVersion.version)).where(MappingVersion.project_id == project_id))
    if version is None:
        session.add(MappingVersion(project_id=project_id, version=1))
        session.flush()
        return 1
    return version


def freeze(session: Session, project_id: str) -> int:
    """Close the current version for an export and open the next one."""
    version = current_version(session, project_id)
    session.add(MappingVersion(project_id=project_id, version=version + 1))
    session.flush()
    return version


def _new_pseudonym(session: Session, project_id: str, category: str, taken: set[str] | None = None) -> str:
    """``taken``: the project's pseudonyms, preloaded by a caller creating
    many entities (one query instead of one per entity)."""
    while True:
        candidate = f"[[{category}_{secrets.token_hex(HEX_LEN // 2).upper()}]]"
        if taken is not None:
            if candidate not in taken:
                taken.add(candidate)
                return candidate
            continue
        clash = session.scalar(select(Mapping.id).where(Mapping.project_id == project_id,
                                                        Mapping.pseudonym == candidate).limit(1))
        if clash is None:
            return candidate


def taken_pseudonyms(session: Session, project_id: str) -> set[str]:
    return set(session.scalars(select(Mapping.pseudonym).where(Mapping.project_id == project_id)))


def assign(session: Session, keys: ProjectKeys, entity: Entity, value: str, *, new: bool = False,
           taken: set[str] | None = None) -> str:
    """Give an entity its pseudonym (idempotent). ``new``: the entity was just
    created, it cannot have one yet."""
    if not new:
        existing = session.scalar(select(Mapping.pseudonym).where(Mapping.entity_id == entity.id,
                                                                   Mapping.strategy == "token").limit(1))
        if existing:
            return existing
    mapping = Mapping(id=new_id(), project_id=entity.project_id, entity_id=entity.id,
                      pseudonym=_new_pseudonym(session, entity.project_id, entity.entity_type, taken),
                      strategy="token", encrypted_original_value=b"",
                      mapping_version=current_version(session, entity.project_id))
    mapping.encrypted_original_value = Vault.seal(keys, value, kind="mapping", object_id=mapping.id, field="value")
    session.add(mapping)
    if taken is None:
        session.flush()
    return mapping.pseudonym


def pseudonym_for(session: Session, entity: Entity) -> str | None:
    """Pseudonym used in new exports: the one of the entity this one was merged into, if any."""
    seen = set()
    while entity.merged_into_id and entity.id not in seen:
        seen.add(entity.id)
        target = session.get(Entity, entity.merged_into_id)
        if target is None:
            break
        entity = target
    return session.scalar(select(Mapping.pseudonym).where(Mapping.entity_id == entity.id,
                                                          Mapping.strategy == "token").limit(1))


def fake_for(session: Session, keys: ProjectKeys, entity: Entity, original: str, language: str = "fr",
             taken_values: set[str] | None = None) -> str:
    """The entity's fictitious value (created once, then reused). Unique in
    the project and different from every known real value."""
    from datacool.transformations.fake import fake_value, seed

    existing = session.scalar(select(Mapping.pseudonym).where(Mapping.entity_id == entity.id,
                                                              Mapping.strategy == "fake").limit(1))
    if existing:
        return existing
    for attempt in range(50):
        candidate = fake_value(entity.entity_type, original, seed(keys.lookup, entity.id, attempt), language)[:64]
        clash = session.scalar(select(Mapping.id).where(Mapping.project_id == entity.project_id,
                                                        Mapping.pseudonym == candidate).limit(1))
        if clash is None and (taken_values is None or candidate.casefold() not in taken_values):
            break
    else:
        raise RuntimeError("fake_value_exhausted")
    row = Mapping(id=new_id(), project_id=entity.project_id, entity_id=entity.id, pseudonym=candidate,
                  strategy="fake", encrypted_original_value=b"",
                  mapping_version=current_version(session, entity.project_id))
    row.encrypted_original_value = Vault.seal(keys, original, kind="mapping", object_id=row.id, field="value")
    session.add(row)
    session.flush()
    return candidate


def fake_values(session: Session, keys: ProjectKeys, version: int) -> dict[str, str]:
    """fake value → original, as of ``version`` (for restoration)."""
    out: dict[str, str] = {}
    rows = session.scalars(select(Mapping).where(Mapping.project_id == keys.project_id, Mapping.strategy == "fake",
                                                 Mapping.mapping_version <= version))
    for row in rows:
        out[row.pseudonym] = Vault.open(keys, row.encrypted_original_value, kind="mapping", object_id=row.id,
                                        field="value")
    return out


def lookup(session: Session, keys: ProjectKeys, pseudonym: str, version: int) -> tuple[str | None, str]:
    """Original value of a pseudonym as of ``version``. Returns (value, status):
    ok | unknown | after_version."""
    rows = session.scalars(select(Mapping).where(Mapping.project_id == keys.project_id,
                                                 Mapping.pseudonym == pseudonym)
                           .order_by(Mapping.mapping_version.desc())).all()
    if not rows:
        return None, "unknown"
    for row in rows:
        if row.mapping_version <= version:
            return Vault.open(keys, row.encrypted_original_value, kind="mapping", object_id=row.id, field="value"), "ok"
    return None, "after_version"


def belongs_to_other_project(session: Session, project_id: str, pseudonym: str) -> bool:
    return session.scalar(select(Mapping.id).where(Mapping.pseudonym == pseudonym,
                                                   Mapping.project_id != project_id).limit(1)) is not None


def revalue(session: Session, keys: ProjectKeys, entity: Entity, value: str) -> None:
    """The entity's value changed (renamed by its source of truth): same
    pseudonym, new value from the current version on. Older versions keep
    restoring the old value."""
    pseudonym = session.scalar(select(Mapping.pseudonym).where(Mapping.entity_id == entity.id).limit(1))
    if pseudonym is None:
        assign(session, keys, entity, value)
        return
    version = current_version(session, entity.project_id)
    row = session.scalars(select(Mapping).where(Mapping.project_id == entity.project_id,
                                                Mapping.pseudonym == pseudonym,
                                                Mapping.mapping_version == version)).first()
    if row is None:
        row = Mapping(id=new_id(), project_id=entity.project_id, entity_id=entity.id, pseudonym=pseudonym,
                      strategy="token", encrypted_original_value=b"", mapping_version=version)
        session.add(row)
    row.encrypted_original_value = Vault.seal(keys, value, kind="mapping", object_id=row.id, field="value")
    session.flush()
