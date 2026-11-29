"""Detection and known-value propagation, stored as occurrences."""

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from datacool.documents.models import Document
from datacool.entity_resolution.models import DictionaryTerm, EntityOccurrence
from datacool.ingestion.interfaces import Fragment, NormalisedDocument
from datacool.recognizers.consolidate import detect
from datacool.recognizers.dictionary import TermRecognizer
from datacool.recognizers.interfaces import EntityRecognizer, Span
from datacool.vault.service import ProjectKeys, Vault

# Values shorter than this are not propagated: "H" or "SA" would match everywhere.
MIN_PROPAGATED_LENGTH = 3


def dictionary_recognizer(session: Session, keys: ProjectKeys) -> TermRecognizer:
    terms = [
        (t.category, Vault.open(keys, t.encrypted_value, kind="dictionary", object_id=t.id, field="value"))
        for t in session.scalars(select(DictionaryTerm).where(DictionaryTerm.project_id == keys.project_id))
    ]
    return TermRecognizer(terms, name="dictionary", confidence=0.95)


def detect_document(session: Session, doc: Document, nd: NormalisedDocument, rules: dict, language: str,
                    dictionary: TermRecognizer, ner: EntityRecognizer | None) -> int:
    """``ner`` is None only when the policy needs no NER category; a missing
    engine is handled by the caller (degraded mode), never silently here."""
    session.execute(delete(EntityOccurrence).where(EntityOccurrence.document_id == doc.id))
    texts = [f.text for f in nd.fragments]
    model_spans = ner.analyze_batch(texts, language) if ner is not None else [[] for _ in texts]
    count = 0
    for index, fragment in enumerate(nd.fragments):
        for span in detect(fragment.text, language, extra=(dictionary,), precomputed=model_spans[index]):
            if span.secret or rules.get(span.category, {}).get("detect"):
                session.add(_occurrence(doc, index, fragment, span))
                count += 1
    session.flush()
    return count


def propagate(session: Session, doc: Document, nd: NormalisedDocument, known: TermRecognizer, language: str) -> int:
    """Second pass: values already detected anywhere in the project are
    searched in this document too."""
    existing: dict[int, list[tuple[int, int]]] = {}
    for occ in session.scalars(select(EntityOccurrence).where(EntityOccurrence.document_id == doc.id)):
        existing.setdefault(occ.fragment_index, []).append((occ.text_start, occ.text_end))
    added = 0
    for index, fragment in enumerate(nd.fragments):
        taken = existing.setdefault(index, [])
        for span in sorted(known.analyze(fragment.text, language), key=lambda s: (s.start - s.end, s.start, s.category)):
            if any(s < span.end and span.start < e for s, e in taken):
                continue
            session.add(_occurrence(doc, index, fragment, span))
            taken.append((span.start, span.end))
            added += 1
    session.flush()
    return added


def known_values(session: Session, project_id: str, categories: set[str],
                 value_of, keys: ProjectKeys | None = None) -> list[tuple[str, str]]:  # type: ignore[no-untyped-def]
    """Values detected in the project's documents. With ``keys``, also the
    composite identities of tables ("Prénom Nom" built from two columns):
    the export control knows them, so a free-text mention of the person
    elsewhere must be protected before, not only blocked at export."""
    terms = set()
    for occ in session.scalars(select(EntityOccurrence).where(
            EntityOccurrence.project_id == project_id, EntityOccurrence.secret.is_(False),
            EntityOccurrence.category.in_(categories))):
        values = [value_of(occ)]
        if keys is not None and occ.encrypted_resolution_value:
            values.append(Vault.open(keys, occ.encrypted_resolution_value, kind="occurrence", object_id=occ.id,
                                     field="resolution_value"))
        for raw in values:
            value = " ".join(raw.split())
            if len(value) >= MIN_PROPAGATED_LENGTH:
                terms.add((occ.category, value))
    return sorted(terms)


def _occurrence(doc: Document, index: int, fragment: Fragment, span: Span) -> EntityOccurrence:
    return EntityOccurrence(
        project_id=doc.project_id, document_id=doc.id, category=span.category, secret=span.secret,
        fragment_index=index, page_number=fragment.page, text_start=span.start, text_end=span.end,
        bounding_box=list(fragment.bbox) if fragment.bbox else None, row_index=fragment.row,
        column_index=fragment.column, detector=span.detector[:32], confidence=span.confidence,
    )
