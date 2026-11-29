"""Key rotation.

Master key: re-wraps every project key and re-encrypts what the master key
protects directly (project names, idempotency responses). Project data key:
re-encrypts every sealed field and every file of the project under a new key
version, then removes the old one.

The lookup key (HMAC) is never rotated: digests, date shifts, scale factors
and fake-value seeds derive from it, and rotating it would silently change
pseudonymised outputs and break restoration of earlier exports.

Crash safety: database changes happen in one transaction; files are written
under new names before it commits, old files are deleted only after it did.
A crash leaves either the old state or the new one, plus orphan files.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.documents.models import Document
from datacool.entity_resolution.models import (DictionaryTerm, Entity, EntityAlias, EntityExternalRef,
                                            EntityOccurrence)
from datacool.exports.models import Export
from datacool.idempotency.models import IdempotencyRecord
from datacool.projects.models import Project
from datacool.security import crypto
from datacool.storage.blobs import BlobStore
from datacool.structured.models import ColumnRule
from datacool.vault.models import Mapping, ProjectKey
from datacool.vault.service import DATA, ProjectKeys, Vault, _aad, _wrap_aad


@dataclass(frozen=True)
class SealedField:
    model: type
    column: str
    kind: str
    field: str


# Every column encrypted with a project data key. test_rotation checks that
# every LargeBinary column of the schema is listed here or in NOT_PROJECT_DATA.
FIELDS = (
    SealedField(Document, "filename_enc", "document", "filename"),
    SealedField(Entity, "encrypted_canonical_value", "entity", "canonical"),
    SealedField(EntityAlias, "encrypted_alias_value", "alias", "value"),
    SealedField(Mapping, "encrypted_original_value", "mapping", "value"),
    SealedField(DictionaryTerm, "encrypted_value", "dictionary", "value"),
    SealedField(DictionaryTerm, "encrypted_external_id", "dictionary", "external_id"),
    SealedField(EntityExternalRef, "encrypted_external_id", "external_ref", "id"),
    SealedField(EntityOccurrence, "encrypted_resolution_value", "occurrence", "resolution_value"),
    SealedField(EntityOccurrence, "encrypted_row_key", "occurrence", "row_key"),
    SealedField(ColumnRule, "encrypted_header", "column_rule", "header"),
)
NOT_PROJECT_DATA = {
    ("project_keys", "wrapped_key"),  # master key
    ("projects", "name_enc"), ("projects", "description_enc"),  # master key
    ("idempotency_records", "encrypted_response"),  # master key
    ("entity_occurrences", "sheet_name_enc"), ("entity_occurrences", "json_path_enc"),  # never written
    ("mappings", "encrypted_transformation_parameters"),  # never written
}
BLOBS = ((Document, "blob_ref", "original"), (Document, "extraction_ref", "extraction"), (Export, "blob_ref", "export"))


def rotate_master(session: Session, old: bytes, new: bytes) -> dict:
    """Re-wrap and re-encrypt under ``new``. The caller commits."""
    counts = {"project_keys": 0, "projects": 0, "idempotency": 0}
    for row in session.scalars(select(ProjectKey)):
        aad = _wrap_aad(row.project_id, row.purpose, row.key_version)
        row.wrapped_key = crypto.encrypt(new, crypto.decrypt(old, row.wrapped_key, aad), aad)
        counts["project_keys"] += 1
    for p in session.scalars(select(Project)):
        for column, field in (("name_enc", "name"), ("description_enc", "description")):
            blob = getattr(p, column)
            if blob:
                aad = _aad(p.id, "project", p.id, field)
                setattr(p, column, crypto.encrypt(new, crypto.decrypt(old, blob, aad), aad))
        counts["projects"] += 1
    for r in session.scalars(select(IdempotencyRecord).where(IdempotencyRecord.encrypted_response.is_not(None))):
        aad = f"internal:idempotency:{r.id}".encode()
        r.encrypted_response = crypto.encrypt(new, crypto.decrypt(old, r.encrypted_response, aad), aad)
        counts["idempotency"] += 1
    return counts


def rotate_project_data_key(session: Session, vault: Vault, blobs: BlobStore, project_id: str) -> tuple[dict, list[str]]:
    """Re-encrypt one project under a new data key version. The caller
    commits, then deletes the returned old file references."""
    old = vault.project_keys(session, project_id)
    current = session.scalars(select(ProjectKey).where(ProjectKey.project_id == project_id,
                                                       ProjectKey.purpose == DATA)
                              .order_by(ProjectKey.key_version.desc())).first()
    version = current.key_version + 1
    new = ProjectKeys(project_id, crypto.new_key(), old.lookup)
    counts: dict[str, int] = {}
    for f in FIELDS:
        rows = session.scalars(select(f.model).where(f.model.project_id == project_id)) \
            if hasattr(f.model, "project_id") else _by_entity(session, f.model, project_id)
        for row in rows:
            blob = getattr(row, f.column)
            if blob:
                value = Vault.open(old, blob, kind=f.kind, object_id=row.id, field=f.field)
                setattr(row, f.column, Vault.seal(new, value, kind=f.kind, object_id=row.id, field=f.field))
                counts[f.kind] = counts.get(f.kind, 0) + 1
    stale: list[str] = []
    for model, column, kind in BLOBS:
        for row in session.scalars(select(model).where(model.project_id == project_id)):
            ref = getattr(row, column)
            if ref:
                setattr(row, column, blobs.put(new, blobs.get(old, ref, kind=kind), kind=kind))
                stale.append(ref)
    session.add(ProjectKey(project_id=project_id, purpose=DATA, key_version=version,
                           wrapped_key=crypto.encrypt(vault._master, new.data, _wrap_aad(project_id, DATA, version))))
    for row in session.scalars(select(ProjectKey).where(ProjectKey.project_id == project_id, ProjectKey.purpose == DATA,
                                                        ProjectKey.key_version < version)):
        session.delete(row)
    counts["files"] = len(stale)
    return counts, stale


def _by_entity(session: Session, model: type, project_id: str):  # type: ignore[no-untyped-def]
    return session.scalars(select(model).join(Entity, model.entity_id == Entity.id)
                           .where(Entity.project_id == project_id))
