from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.context import AppContext
from datacool.documents.models import Document, DocumentStatus
from datacool.ingestion.sniff import sniff
from datacool.projects.service import get_project

ORIGINAL = "original"


class UploadTooLarge(ValueError):
    pass


@dataclass
class DocumentView:
    id: str
    filename: str
    mime_type: str | None
    size_bytes: int
    status: str
    rejection_reason: str | None
    duplicate_of: str | None
    created_at: datetime


def import_document(session: Session, ctx: AppContext, project_id: str, filename: str, data: bytes) -> Document:
    get_project(session, project_id)
    if len(data) > ctx.settings.max_upload_bytes:
        raise UploadTooLarge()
    keys = ctx.vault.project_keys(session, project_id)
    sniffed = sniff(data, filename)
    doc = Document(project_id=project_id, filename_enc=b"", mime_type=sniffed.mime_type or "unknown",
                   size_bytes=len(data), content_digest=ctx.vault.digest(keys, data), blob_ref="")
    session.add(doc)
    session.flush()
    doc.filename_enc = ctx.vault.seal(keys, filename, kind="document", object_id=doc.id, field="filename")
    if sniffed.rejection:
        # Rejected files are not stored: only the reason is kept.
        doc.status, doc.rejection_reason = DocumentStatus.REJECTED, sniffed.rejection
    else:
        doc.blob_ref = ctx.blobs.put(keys, data, kind=ORIGINAL)
    audit.record(session, "document.imported", project_id=project_id, object_type="document",
                 object_id=doc.id, status=doc.status, mime=_mime_code(doc.mime_type),
                 size_bytes=len(data), rejection=doc.rejection_reason)
    session.commit()
    return doc


def read_original(session: Session, ctx: AppContext, doc: Document) -> bytes:
    keys = ctx.vault.project_keys(session, doc.project_id)
    return ctx.blobs.get(keys, doc.blob_ref, kind=ORIGINAL)


def list_documents(session: Session, ctx: AppContext, project_id: str) -> list[DocumentView]:
    keys = ctx.vault.project_keys(session, project_id)
    docs = session.scalars(select(Document).where(Document.project_id == project_id).order_by(Document.created_at))
    seen: dict[str, str] = {}
    views = []
    for d in docs:
        dup = seen.get(d.content_digest)
        seen.setdefault(d.content_digest, d.id)
        views.append(DocumentView(
            id=d.id,
            filename=ctx.vault.open(keys, d.filename_enc, kind="document", object_id=d.id, field="filename"),
            mime_type=None if d.mime_type == "unknown" else d.mime_type,
            size_bytes=d.size_bytes, status=d.status, rejection_reason=d.rejection_reason,
            duplicate_of=dup, created_at=d.created_at,
        ))
    return views


def delete_document(session: Session, ctx: AppContext, project_id: str, document_id: str) -> None:
    doc = session.get(Document, document_id)
    if doc is None or doc.project_id != project_id:
        raise LookupError(document_id)
    ref = doc.blob_ref
    session.delete(doc)
    audit.record(session, "document.deleted", project_id=project_id, object_type="document", object_id=document_id)
    session.commit()
    if ref:
        ctx.blobs.delete(project_id, ref)


def _mime_code(mime: str) -> str:
    return {
        "application/pdf": "pdf", "image/png": "png", "image/jpeg": "jpeg", "image/tiff": "tiff",
        "text/csv": "csv", "text/markdown": "markdown", "text/plain": "txt", "application/json": "json",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    }.get(mime, "unknown")
