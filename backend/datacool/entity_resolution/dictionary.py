"""Business dictionary (Level 4), fed by hand or programmatically.

``DictionarySource`` is the extension point for external registries (an
application's collaborators, clients, sites...). Datacool never calls them
itself: an integration pushes terms through ``import_terms`` / the API.
Terms are encrypted; the lookup digest deduplicates without decrypting.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.db import new_id
from datacool.entity_resolution.keys import resolution_key
from datacool.entity_resolution.models import DictionaryTerm
from datacool.policies.templates import CATEGORIES
from datacool.vault.service import ProjectKeys, Vault


@dataclass(frozen=True)
class TermRecord:
    category: str
    value: str
    external_id: str | None = None


class DictionarySource(Protocol):
    name: str  # stable code, e.g. "mission-os"

    def terms(self) -> Iterable[TermRecord]: ...


def import_terms(session: Session, keys: ProjectKeys, records: Iterable[TermRecord], source: str) -> dict:
    existing = set(session.scalars(select(DictionaryTerm.lookup_digest)
                                   .where(DictionaryTerm.project_id == keys.project_id)))
    added = skipped = 0
    for r in records:
        value = " ".join(r.value.split())
        if r.category not in CATEGORIES or not 2 <= len(value) <= 200:
            skipped += 1
            continue
        digest = Vault.digest(keys, f"{r.category}:{resolution_key(r.category, value)}")
        if digest in existing:
            skipped += 1
            continue
        term = DictionaryTerm(id=new_id(), project_id=keys.project_id, category=r.category, encrypted_value=b"",
                              lookup_digest=digest, source=source[:32])
        term.encrypted_value = Vault.seal(keys, value, kind="dictionary", object_id=term.id, field="value")
        if r.external_id:
            term.encrypted_external_id = Vault.seal(keys, r.external_id, kind="dictionary", object_id=term.id,
                                                    field="external_id")
        session.add(term)
        existing.add(digest)
        added += 1
    audit.record(session, "dictionary.imported", project_id=keys.project_id, source=source[:32],
                 added=added, skipped=skipped)
    session.commit()
    return {"added": added, "skipped": skipped}


def import_from(session: Session, keys: ProjectKeys, source: DictionarySource) -> dict:
    return import_terms(session, keys, source.terms(), source.name)
