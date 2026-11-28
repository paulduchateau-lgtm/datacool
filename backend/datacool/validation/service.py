"""Document issues: what blocks a file, what only appears in the summary.

Blocking issues put the document in exception: it is not exported until a
person resolves them. Warnings never block; they are listed in the batch
summary (removed metadata, excluded images, uncertain identities...).
"""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.documents.models import Document, DocumentStatus
from datacool.validation.models import ValidationResult

BLOCKING = {
    "page_not_processed", "ocr_low_confidence", "extraction_failed", "format_not_supported_yet",
    "known_value_in_output", "residual_identifier", "ner_unavailable",
    "sensitive_json_keys", "rows_not_processed", "cells_not_processed",
}
# Resolution actions allowed per blocking code.
ACTIONS = {
    "page_not_processed": {"exclude_document", "accept_without_zone"},
    "ocr_low_confidence": {"exclude_document", "accept_without_zone"},
    "extraction_failed": {"exclude_document"},
    "format_not_supported_yet": {"exclude_document"},
    "known_value_in_output": {"exclude_document"},
    "residual_identifier": {"exclude_document", "accept_as_is"},
    # No "accept": a document detected without the required engine cannot be exported.
    "ner_unavailable": {"exclude_document", "reprocess"},
    # JSON keys are structure: they are not transformed, so a sensitive-looking key blocks.
    "sensitive_json_keys": {"exclude_document", "accept_as_is"},
    "rows_not_processed": {"exclude_document"},
    "cells_not_processed": {"exclude_document"},
}


def replace_auto_issues(session: Session, doc: Document, issues: list[tuple[str, str, dict]]) -> None:
    """Recompute a document's issues. Resolved ones are kept and not raised again."""
    resolved = {
        (r.check_code, r.details.get("page"))
        for r in session.scalars(select(ValidationResult).where(
            ValidationResult.document_id == doc.id, ValidationResult.status == "resolved"))
    }
    session.execute(delete(ValidationResult).where(ValidationResult.document_id == doc.id,
                                                   ValidationResult.status == "open"))
    for code, severity, details in issues:
        if (code, details.get("page")) not in resolved:
            session.add(ValidationResult(project_id=doc.project_id, document_id=doc.id, check_code=code,
                                         severity=severity, details=details))
    session.flush()
    refresh_status(session, doc)


def refresh_status(session: Session, doc: Document) -> None:
    if doc.status in (DocumentStatus.REJECTED, DocumentStatus.IMPORTED, DocumentStatus.PROCESSING):
        return
    blocking = session.scalar(select(ValidationResult.id).where(
        ValidationResult.document_id == doc.id, ValidationResult.status == "open",
        ValidationResult.severity == "blocking").limit(1))
    doc.status = DocumentStatus.EXCEPTION if blocking else DocumentStatus.READY


def resolve_issue(session: Session, project_id: str, issue_id: str, action: str) -> None:
    issue = session.get(ValidationResult, issue_id)
    if issue is None or issue.project_id != project_id:
        raise LookupError(issue_id)
    if action not in ACTIONS.get(issue.check_code, set()):
        raise ValueError("action_not_allowed")
    doc = session.get(Document, issue.document_id)
    if action == "reprocess":
        # Detection runs again at the next processing job; the issue comes
        # back by itself if the engine is still missing.
        session.delete(issue)
        if doc is not None and doc.extraction_ref:
            doc.status = DocumentStatus.PROCESSING
        audit.record(session, "issue.reprocess", project_id=project_id, object_type="issue", object_id=issue_id)
        session.commit()
        return
    issue.status, issue.resolution = "resolved", action
    if action == "exclude_document" and doc is not None:
        doc.excluded = True
    session.flush()
    if doc is not None:
        refresh_status(session, doc)
    audit.record(session, "issue.resolved", project_id=project_id, object_type="issue", object_id=issue.id,
                 code=issue.check_code, resolution=action)
    session.commit()


def open_issues(session: Session, project_id: str) -> list[ValidationResult]:
    return list(session.scalars(select(ValidationResult).where(
        ValidationResult.project_id == project_id, ValidationResult.status == "open")
        .order_by(ValidationResult.created_at)))


def reopen_issue(session: Session, project_id: str, issue_id: str) -> None:
    """Undo a resolution. An excluded document comes back (unless another
    resolved issue still excludes it)."""
    issue = session.get(ValidationResult, issue_id)
    if issue is None or issue.project_id != project_id:
        raise LookupError(issue_id)
    if issue.status != "resolved":
        raise ValueError("nothing_to_undo")
    was_exclusion = issue.resolution == "exclude_document"
    issue.status, issue.resolution = "open", None
    session.flush()
    doc = session.get(Document, issue.document_id)
    if doc is not None:
        if was_exclusion and not session.scalar(select(ValidationResult.id).where(
                ValidationResult.document_id == doc.id, ValidationResult.resolution == "exclude_document").limit(1)):
            doc.excluded = False
        refresh_status(session, doc)
    audit.record(session, "issue.reopened", project_id=project_id, object_type="issue", object_id=issue.id)
    session.commit()
