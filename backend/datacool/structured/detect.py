"""Detection in structured files, column by column.

- Column with a category: the whole cell is one value of that category.
- First name + last name columns of the same table: one person per row
  ("Prénom Nom"), with the row's key column (employee number...) if any, so
  homonyms with different keys stay different people.
- Text columns without a certain category ("detect", "free_text"): full
  detection in each cell (NER, rules, heuristics, dictionary).
- Secret columns: deleted, never mapped.
"""

from collections import defaultdict

from sqlalchemy import delete
from sqlalchemy.orm import Session

from datacool.db import new_id
from datacool.documents.models import Document
from datacool.entity_resolution.models import EntityOccurrence
from datacool.ingestion.interfaces import NormalisedDocument
from datacool.recognizers.consolidate import detect
from datacool.recognizers.interfaces import EntityRecognizer, Span
from datacool.structured.rules import effective_rules
from datacool.vault.service import ProjectKeys, Vault

TEXT_ROLES = {"detect", "free_text"}


def detect_structured(session: Session, keys: ProjectKeys, doc: Document, nd: NormalisedDocument, policy: dict,
                      language: str, dictionary, ner: EntityRecognizer | None) -> int:  # type: ignore[no-untyped-def]
    session.execute(delete(EntityOccurrence).where(EntityOccurrence.document_id == doc.id))
    rules = effective_rules(session, keys, doc, nd, policy)
    person = _person_rows(nd, rules)
    text_cells = [i for e in rules if e.rule.role in TEXT_ROLES and e.rule.transformation != "keep"
                  for i in e.profile.cells if nd.fragments[i].text.strip()]
    model = dict(zip(text_cells, ner.analyze_batch([nd.fragments[i].text for i in text_cells], language)
                     if ner and text_cells else [[] for _ in text_cells], strict=True))
    count = 0
    for e in rules:
        r = e.rule
        for i in e.profile.cells:
            text = nd.fragments[i].text
            if not text.strip() or r.transformation == "keep" and r.role != "secret":
                continue
            if r.role in TEXT_ROLES:
                for span in detect(text, language, extra=(dictionary,), precomputed=model.get(i)):
                    if span.secret or policy.get(span.category, {}).get("detect"):
                        session.add(_occ(doc, i, nd, span, r.id, None, None, None, keys))
                        count += 1
                continue
            start = len(text) - len(text.lstrip())
            end = len(text.rstrip())
            category = r.category or "REF"
            span = Span(start, end, category, 1.0, f"column.{category.lower()}", secret=r.role == "secret")
            composite, row_key = person.get(i, (None, None))
            session.add(_occ(doc, i, nd, span, r.id, r.role, composite, row_key, keys))
            count += 1
    session.flush()
    return count


def _person_rows(nd: NormalisedDocument, rules) -> dict[int, tuple[str, str | None]]:  # type: ignore[no-untyped-def]
    """Fragment index → ("Prénom Nom", row key) for first/last name cells."""
    by_role = {e.rule.role: e for e in rules if e.rule.role in ("first_name", "last_name", "person_key")}
    if "last_name" not in by_role:
        return {}
    rows: dict[tuple, dict[str, int]] = defaultdict(dict)
    for role, e in by_role.items():
        for i in e.profile.cells:
            f = nd.fragments[i]
            rows[(f.table, f.sheet, f.row)][role] = i
    out = {}
    for cells in rows.values():
        last = nd.fragments[cells["last_name"]].text.strip() if "last_name" in cells else ""
        first = nd.fragments[cells["first_name"]].text.strip() if "first_name" in cells else ""
        key = nd.fragments[cells["person_key"]].text.strip() if "person_key" in cells else None
        value = " ".join(v for v in (first, last) if v)
        for role in ("first_name", "last_name"):
            if role in cells and value:
                out[cells[role]] = (value, key or None)
    return out


def _occ(doc: Document, index: int, nd: NormalisedDocument, span: Span, rule_id: str, role: str | None,
         composite: str | None, row_key: str | None, keys: ProjectKeys) -> EntityOccurrence:
    f = nd.fragments[index]
    occ = EntityOccurrence(id=new_id(), project_id=doc.project_id, document_id=doc.id, category=span.category,
                           secret=span.secret, fragment_index=index, page_number=f.table, text_start=span.start,
                           text_end=span.end, row_index=f.row, column_index=f.column, detector=span.detector[:32],
                           confidence=span.confidence, column_rule_id=rule_id, role=role)
    if composite:
        occ.encrypted_resolution_value = Vault.seal(keys, composite, kind="occurrence", object_id=occ.id,
                                                    field="resolution_value")
    if row_key:
        occ.encrypted_row_key = Vault.seal(keys, row_key, kind="occurrence", object_id=occ.id, field="row_key")
    return occ
