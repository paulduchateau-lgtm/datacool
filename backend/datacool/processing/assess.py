"""Automatic checks after processing: which documents are ready, which are
in exception, what goes to the batch summary."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.documents.models import Document
from datacool.entity_resolution.models import Entity, EntityOccurrence
from datacool.entity_resolution.service import open_candidates
from datacool.ingestion.interfaces import NormalisedDocument
from datacool.validation.service import BLOCKING, replace_auto_issues

# Elements removed from the export by construction: reported, not blocking.
_REMOVED = {"image": "images_excluded", "metadata": "metadata_removed", "comments": "comments_removed",
            "tracked_changes": "tracked_changes_removed", "embedded_object": "embedded_object_removed",
            "ocr_no_text": "ocr_no_text", "hidden_sheet": "hidden_content_removed",
            "hidden_cells": "hidden_content_removed", "formulas_as_values": "formulas_as_values",
            "formula_without_value": "formula_without_value", "formula_injection": "formula_injection_neutralised",
            "external_links": "external_links_removed"}


def assess(session: Session, doc: Document, nd: NormalisedDocument, ner_needed: str | None = None) -> None:
    """``ner_needed``: model the policy requires. A document detected without
    it is blocked (degraded mode), whatever the other checks say."""
    issues: list[tuple[str, str, dict]] = []
    engines = (doc.detection_engines or "").split(",")
    if ner_needed and ner_needed not in engines:
        reason = next((e.split(":", 1)[1] for e in engines if e.startswith("ner_missing:")), "model_not_used")
        issues.append(("ner_unavailable", "blocking", {"reason": reason}))
    for item in nd.unprocessed:
        if item.code in BLOCKING:
            issues.append((item.code, "blocking", {"page": item.page, "count": item.count}))
        elif item.code in _REMOVED:
            issues.append((_REMOVED[item.code], "warning", {"page": item.page, "count": item.count}))
    issues += _identity_issues(session, doc)
    replace_auto_issues(session, doc, issues)


def _identity_issues(session: Session, doc: Document) -> list[tuple[str, str, dict]]:
    """Uncertain identities get a distinct pseudonym (the file stays
    exportable); the summary says consistency is limited."""
    per_entity = Counter(session.scalars(select(EntityOccurrence.entity_id).where(
        EntityOccurrence.document_id == doc.id, EntityOccurrence.entity_id.is_not(None))))
    ambiguous = suggested = 0
    for entity_id, count in per_entity.items():
        entity = session.get(Entity, entity_id)
        if entity is None or entity.merged_into_id:
            continue
        candidates = open_candidates(session, entity_id)
        if len(candidates) >= 2:
            ambiguous += count
        elif candidates:
            suggested += count
    out = []
    if ambiguous:
        out.append(("identity_ambiguous", "warning", {"count": ambiguous}))
    if suggested:
        out.append(("identity_suggestion", "info", {"count": suggested}))
    return out
