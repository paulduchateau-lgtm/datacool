"""Apply the policy to a document's fragments."""

from collections import Counter
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from cloak.documents.models import Document
from cloak.entity_resolution.models import Entity, EntityOccurrence
from cloak.ingestion.interfaces import NormalisedDocument
from cloak.transformations.apply import render
from cloak.vault import mappings


@dataclass
class RenderedDocument:
    texts: list[str]
    strategies: Counter = field(default_factory=Counter)
    # Values that must not appear in the output (transformed ones).
    protected: set[tuple[str, str]] = field(default_factory=set)
    # Values a person or the policy chose to keep in clear.
    kept: set[str] = field(default_factory=set)
    kept_categories: Counter = field(default_factory=Counter)


def render_document(session: Session, doc: Document, nd: NormalisedDocument, rules: dict,
                    shift_days: int) -> RenderedDocument:
    by_fragment: dict[int, list[EntityOccurrence]] = {}
    for occ in session.scalars(select(EntityOccurrence).where(EntityOccurrence.document_id == doc.id)):
        by_fragment.setdefault(occ.fragment_index, []).append(occ)
    out = RenderedDocument(texts=[])
    pseudonyms: dict[str, str | None] = {}
    for index, fragment in enumerate(nd.fragments):
        text, cursor, parts = fragment.text, 0, []
        for occ in sorted(by_fragment.get(index, []), key=lambda o: o.text_start):
            if occ.text_start < cursor:
                continue  # overlapping mention already replaced
            value = text[occ.text_start:occ.text_end]
            transformation = _transformation(session, occ, rules)
            pseudonym = None
            if transformation == "token" and occ.entity_id:
                if occ.entity_id not in pseudonyms:
                    pseudonyms[occ.entity_id] = mappings.pseudonym_for(session, session.get(Entity, occ.entity_id))
                pseudonym = pseudonyms[occ.entity_id]
            rep = render(occ.category, value, transformation, pseudonym=pseudonym, secret=occ.secret,
                         shift_days=shift_days)
            out.strategies[rep.strategy] += 1
            if rep.strategy == "keep":
                out.kept.add(value)
                out.kept_categories[occ.category] += 1
            else:
                out.protected.add((occ.category, value))
            parts += [text[cursor:occ.text_start], rep.text]
            cursor = occ.text_end
        parts.append(text[cursor:])
        out.texts.append("".join(parts))
    return out


def _transformation(session: Session, occ: EntityOccurrence, rules: dict) -> str:
    if occ.decision == "keep":
        return "keep"
    if occ.decision != "transform" and occ.entity_id:
        entity = session.get(Entity, occ.entity_id)
        if entity is not None and entity.review_status == "keep":
            return "keep"
    rule = rules.get(occ.category, {})
    transformation = rule.get("transformation", "token")
    if occ.decision == "transform" and transformation == "keep":
        return "token" if occ.entity_id else "delete"
    return transformation
