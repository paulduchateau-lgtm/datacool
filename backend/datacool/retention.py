"""Retention: documents and exports older than the project's retention
period are deleted (rows and encrypted files). The registry (entities,
mappings) is kept: it is what restores answers to earlier exports, and it
goes only with the project. Runs at startup, then daily, and on demand."""

import threading
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.context import AppContext
from datacool.db import session_factory, utcnow
from datacool.documents.models import Document
from datacool.exports.models import Export
from datacool.projects.models import Project


def apply(session: Session, app: AppContext, now=None) -> dict:  # type: ignore[no-untyped-def]
    now = now or utcnow()
    totals = {"documents": 0, "exports": 0}
    for project in session.scalars(select(Project).where(Project.retention_days.is_not(None))):
        limit = now - timedelta(days=project.retention_days)
        refs: list[str] = []
        for model, key in ((Document, "documents"), (Export, "exports")):
            old = [r for r in session.scalars(select(model).where(model.project_id == project.id))
                   if _aware(r.created_at) < limit]
            for row in old:
                refs += [ref for ref in (getattr(row, "blob_ref", None), getattr(row, "extraction_ref", None)) if ref]
                session.delete(row)
            totals[key] += len(old)
            if old:
                audit.record(session, f"retention.{key}_deleted", project_id=project.id, count=len(old),
                             retention_days=project.retention_days)
        session.commit()
        for ref in refs:
            app.blobs.delete(project.id, ref)
    return totals


def _aware(dt):  # type: ignore[no-untyped-def]
    from datetime import UTC

    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def start_daily(app: AppContext, stop: threading.Event) -> threading.Thread:
    def loop() -> None:
        while not stop.is_set():
            with session_factory()() as s:
                apply(s, app)
            stop.wait(24 * 3600)

    thread = threading.Thread(target=loop, daemon=True, name="datacool-retention")
    thread.start()
    return thread
