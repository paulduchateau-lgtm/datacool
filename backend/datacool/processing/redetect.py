"""Re-detection after a policy change."""

from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.documents.models import DocumentStatus
from datacool.processing.pipeline import ANALYSED, _docs


def mark_for_redetection(s: Session, project_id: str) -> int:
    """Analysed documents with an extraction go back to detection; the
    extraction itself (OCR included) is reused."""
    docs = [d for d in _docs(s, project_id, *ANALYSED) if d.extraction_ref]
    for doc in docs:
        doc.status = DocumentStatus.PROCESSING
    audit.record(s, "project.redetection_requested", project_id=project_id, documents=len(docs))
    s.commit()
    return len(docs)
