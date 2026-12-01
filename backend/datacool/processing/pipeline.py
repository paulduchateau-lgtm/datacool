"""``project.process`` job: extract → detect → propagate → resolve → assess.

Each step works on documents by status, so an interrupted job resumes where
it stopped and re-running the job is harmless.
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.db import session_factory
from datacool.documents import extraction_store
from datacool.documents.models import Document, DocumentStatus
from datacool.documents.service import read_original
from datacool.entity_resolution import service as resolution
from datacool.entity_resolution.models import EntityOccurrence
from datacool.extraction import FormatNotSupportedYet, extract
from datacool.extraction.registry import STRUCTURED
from datacool.jobs.runner import JobContext, register
from datacool.ner import service as ner_service
from datacool.policies.models import Policy
from datacool.processing import detection
from datacool.processing.assess import assess
from datacool.structured.detect import detect_structured
from datacool.projects.models import Project
from datacool.recognizers.dictionary import TermRecognizer
from datacool.validation.service import replace_auto_issues

ANALYSED = (DocumentStatus.DETECTED, DocumentStatus.READY, DocumentStatus.EXCEPTION)
log = logging.getLogger("datacool.processing")


def project_rules(session: Session, project: Project) -> dict:
    policy = session.get(Policy, project.default_policy_id) if project.default_policy_id else None
    return dict(policy.rules) if policy else {}


def project_ner(session: Session, project: Project) -> dict:
    policy = session.get(Policy, project.default_policy_id) if project.default_policy_id else None
    return dict(policy.ner or {}) if policy else {}


def _docs(s: Session, project_id: str, *statuses: str) -> list[Document]:
    return list(s.scalars(select(Document).where(Document.project_id == project_id, Document.status.in_(statuses))
                          .order_by(Document.created_at)))


def _extract(ctx: JobContext) -> None:
    pid = ctx.payload["project_id"]
    with session_factory()() as s:
        project, keys = s.get(Project, pid), ctx.app.vault.project_keys(s, pid)
        docs = _docs(s, pid, DocumentStatus.IMPORTED)
        for i, doc in enumerate(docs):
            ctx.check_cancelled()
            try:
                nd = extract(doc.mime_type, read_original(s, ctx.app, doc), (project.language,))
            except FormatNotSupportedYet:
                doc.status = DocumentStatus.EXCEPTION
                replace_auto_issues(s, doc, [("format_not_supported_yet", "blocking", {})])
            except Exception:  # untrusted input: any parser failure is a stable code
                # Type and stack only: the redacting formatter masks the message (ADR 0018).
                log.warning("extraction_failed document=%s", doc.id, exc_info=True)
                doc.status = DocumentStatus.EXCEPTION
                replace_auto_issues(s, doc, [("extraction_failed", "blocking", {})])
            else:
                extraction_store.save(s, ctx.app, keys, doc, nd)
                doc.status = DocumentStatus.PROCESSING
            s.commit()
            ctx.report((i + 1) / max(1, len(docs)))


def _detect(ctx: JobContext) -> None:
    pid = ctx.payload["project_id"]
    with session_factory()() as s:
        project, keys = s.get(Project, pid), ctx.app.vault.project_keys(s, pid)
        rules, dictionary = project_rules(s, project), detection.dictionary_recognizer(s, keys)
        docs = _docs(s, pid, DocumentStatus.PROCESSING)
        ner_config = project_ner(s, project)
        # Loaded once per process; None + reason = degraded mode, recorded on each document.
        ner, missing = ner_service.load_or_none(ctx.app.settings, rules, ner_config) if docs else (None, None)
        for i, doc in enumerate(docs):
            ctx.check_cancelled()
            nd = extraction_store.load(ctx.app, keys, doc)

            def run(model):  # type: ignore[no-untyped-def]
                if doc.mime_type in STRUCTURED:
                    detect_structured(s, keys, doc, nd, rules, project.language, dictionary, model)
                else:
                    detection.detect_document(s, doc, nd, rules, project.language, dictionary, model)
            try:
                run(ner)
            except ner_service.NerUnavailable as exc:
                # The NER process died mid-job: this document and the next ones go
                # to degraded mode (exception, export refused), never silently weaker.
                ner, missing = None, exc.code
                run(None)
            doc.detection_engines = ",".join(["rules", "heuristics", "dictionary",
                                              *([ner_service.engine_label(ner_config)] if ner else []),
                                              *([f"ner_missing:{missing}"] if missing else [])])[:160]
            doc.status = DocumentStatus.DETECTED
            s.commit()
            ctx.report((i + 1) / max(1, len(docs)))


def _propagate(ctx: JobContext) -> None:
    pid = ctx.payload["project_id"]
    with session_factory()() as s:
        project, keys = s.get(Project, pid), ctx.app.vault.project_keys(s, pid)
        cache = extraction_store.ExtractionCache(ctx.app, keys)
        categories = resolution.token_categories(project_rules(s, project))
        # Values seen in documents, plus entities and validated aliases (some pushed by a client).
        terms = sorted(set(detection.known_values(s, pid, categories, _value_reader(s, cache), keys))
                       | set(resolution.known_terms(s, keys, categories)))
        known = TermRecognizer(terms, name="known_value", confidence=0.9, capitalised_single_words=True)
        added = 0
        for doc in _docs(s, pid, *ANALYSED):
            ctx.check_cancelled()
            if not doc.extraction_ref:
                continue
            added += detection.propagate(s, doc, cache.get(doc), known, project.language)
        s.commit()


def _resolve(ctx: JobContext) -> None:
    pid = ctx.payload["project_id"]
    with session_factory()() as s:
        project, keys = s.get(Project, pid), ctx.app.vault.project_keys(s, pid)
        cache = extraction_store.ExtractionCache(ctx.app, keys)
        created = resolution.resolve(s, keys, project_rules(s, project), _value_reader(s, cache))
        audit.record(s, "project.entities_resolved", project_id=pid, entities_created=created)
        s.commit()


def _assess(ctx: JobContext) -> None:
    pid = ctx.payload["project_id"]
    with session_factory()() as s:
        project, keys = s.get(Project, pid), ctx.app.vault.project_keys(s, pid)
        ner_config = project_ner(s, project)
        ner_needed = (ner_service.engine_label(ner_config)
                      if ner_service.required(project_rules(s, project), ner_config) else None)
        docs = _docs(s, pid, *ANALYSED)
        for doc in docs:
            if doc.extraction_ref:
                if doc.status == DocumentStatus.DETECTED:
                    doc.status = DocumentStatus.READY
                assess(s, doc, extraction_store.load(ctx.app, keys, doc), ner_needed)
        counts = {st: sum(1 for d in docs if d.status == st) for st in (DocumentStatus.READY, DocumentStatus.EXCEPTION)}
        audit.record(s, "project.processed", project_id=pid, ready=counts[DocumentStatus.READY],
                     exceptions=counts[DocumentStatus.EXCEPTION])
        s.commit()


def _value_reader(s: Session, cache: extraction_store.ExtractionCache):  # type: ignore[no-untyped-def]
    docs: dict[str, Document] = {}  # the session holds rows weakly: keep them, one query per document

    def value_of(occ: EntityOccurrence) -> str:
        if occ.document_id not in docs:
            docs[occ.document_id] = s.get(Document, occ.document_id)
        nd = cache.get(docs[occ.document_id])
        return nd.fragments[occ.fragment_index].text[occ.text_start:occ.text_end]
    return value_of


# The NER process is never unloaded while a processing job runs (ADR 0019).
register("project.process", [("extract", _extract), ("detect", _detect), ("propagate", _propagate),
                             ("resolve", _resolve), ("assess", _assess)], around=ner_service.activity)
