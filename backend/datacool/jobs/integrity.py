"""``vault.verify`` job: checks that the audit chain is intact and that every
stored document of a project still decrypts with its project key."""

from sqlalchemy import select

from datacool.audit import service as audit
from datacool.db import session_factory
from datacool.documents.models import Document, DocumentStatus
from datacool.documents.service import ORIGINAL
from datacool.jobs.runner import JobContext, JobError, register
from datacool.security.crypto import DecryptionError


def _audit_chain(ctx: JobContext) -> None:
    with session_factory()() as s:
        intact, _ = audit.verify_chain(s)
    if not intact:
        raise JobError("audit_chain_broken")


def _blobs(ctx: JobContext) -> None:
    project_id = ctx.payload["project_id"]
    with session_factory()() as s:
        keys = ctx.app.vault.project_keys(s, project_id)
        docs = s.scalars(select(Document).where(
            Document.project_id == project_id, Document.status != DocumentStatus.REJECTED)).all()
        failures = 0
        for i, doc in enumerate(docs):
            ctx.check_cancelled()
            try:
                ctx.app.blobs.get(keys, doc.blob_ref, kind=ORIGINAL)
            except (DecryptionError, FileNotFoundError):
                failures += 1
            ctx.report((i + 1) / max(1, len(docs)))
        audit.record(s, "vault.verified", project_id=project_id, documents=len(docs), failures=failures)
        s.commit()
    if failures:
        raise JobError("blob_integrity_failed")


register("vault.verify", [("audit_chain", _audit_chain), ("blobs", _blobs)])
