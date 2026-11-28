"""Batch summary (screen L2): ready files, problems, files still processing,
and what the summary must mention (removed elements, uncertain identities,
values kept in clear). Counts and codes only."""

from collections import Counter, defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.documents.models import Document, DocumentStatus
from datacool.entity_resolution.models import Entity, EntitySuggestion
from datacool.exports.models import Export
from datacool.config import Settings
from datacool.ner import service as ner_service
from datacool.ner.engine import status as ner_status
from datacool.processing.pipeline import project_ner, project_rules
from datacool.projects.models import Project
from datacool.validation.models import ValidationResult

IN_PROGRESS = {DocumentStatus.IMPORTED, DocumentStatus.PROCESSING, DocumentStatus.DETECTED}


def summary(session: Session, project: Project, settings: Settings | None = None) -> dict:
    docs = list(session.scalars(select(Document).where(Document.project_id == project.id)))
    status = Counter("excluded" if d.excluded else d.status for d in docs)
    open_issues = list(session.scalars(select(ValidationResult).where(
        ValidationResult.project_id == project.id, ValidationResult.status == "open")))
    blocking = [i for i in open_issues if i.severity == "blocking"]
    notes: dict[str, dict[str, int]] = defaultdict(lambda: {"documents": 0, "count": 0})
    for issue in open_issues:
        if issue.severity != "blocking":
            notes[issue.check_code]["documents"] += 1
            notes[issue.check_code]["count"] += int(issue.details.get("count") or 1)
    entities = list(session.scalars(select(Entity).where(Entity.project_id == project.id,
                                                         Entity.merged_into_id.is_(None))))
    open_suggestions = Counter(session.scalars(select(EntitySuggestion.entity_id).where(
        EntitySuggestion.project_id == project.id, EntitySuggestion.status == "open")))
    rules = project_rules(session, project)
    ner_config = project_ner(session, project)
    needed = ner_service.required(rules, ner_config)
    state = ner_status(settings.model_root, ner_service.engine_label(ner_config)) if settings and needed else None
    last = session.scalars(select(Export).where(Export.project_id == project.id)
                           .order_by(Export.created_at.desc()).limit(1)).first()
    return {
        "documents": {
            "total": len(docs),
            "ready": status[DocumentStatus.READY],
            "exception": status[DocumentStatus.EXCEPTION],
            "in_progress": sum(status[s] for s in IN_PROGRESS),
            "rejected": status[DocumentStatus.REJECTED],
            "excluded": status["excluded"],
        },
        "problems": {"count": len(blocking), "documents": len({i.document_id for i in blocking})},
        "notes": dict(notes),
        "entities": dict(Counter(e.entity_type for e in entities)),
        "identities": {
            "ambiguous": sum(1 for n in open_suggestions.values() if n >= 2),
            "suggested": sum(1 for n in open_suggestions.values() if n == 1),
        },
        "detection": {
            "ner_required": needed,
            "ner_model": ner_service.engine_label(ner_config),
            "ner_available": bool(state and state.available) if needed else None,
            "ner_reason": state.reason if state else None,
            "degraded": bool(needed and state and not state.available),
        },
        "kept_in_clear": sorted(c for c, r in rules.items() if r.get("transformation") == "keep"),
        "last_export": None if last is None else {
            "id": last.id, "created_at": last.created_at.isoformat(), "file_count": last.file_count,
            "validation_status": last.validation_status,
        },
    }
