"""Apply the policy to a document's fragments."""

from collections import Counter
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.documents.models import Document
from datacool.entity_resolution.models import Entity, EntityOccurrence
from datacool.ingestion.interfaces import NormalisedDocument
from datacool.transformations.apply import render
from datacool.structured import render as structured_render
from datacool.vault import mappings


@dataclass
class RenderedDocument:
    texts: list[str]
    strategies: Counter = field(default_factory=Counter)
    # Values that must not appear in the output (transformed ones).
    protected: set[tuple[str, str]] = field(default_factory=set)
    # Values a person or the policy chose to keep in clear.
    kept: set[str] = field(default_factory=set)
    kept_categories: Counter = field(default_factory=Counter)
    # Fictitious values written by this export: the check must not take them for leaks.
    generated: set[str] = field(default_factory=set)
    # Per fragment: (start, end, replacement) on the fragment's original text,
    # values kept in clear excluded. Used to rewrite a file in its own format.
    spans: list[list[tuple[int, int, str]]] = field(default_factory=list)


def render_document(session: Session, doc: Document, nd: NormalisedDocument, rules: dict,
                    shift_days: int, *, keys=None, language: str = "fr") -> RenderedDocument:  # type: ignore[no-untyped-def]
    by_fragment: dict[int, list[EntityOccurrence]] = {}
    for occ in session.scalars(select(EntityOccurrence).where(EntityOccurrence.document_id == doc.id)):
        by_fragment.setdefault(occ.fragment_index, []).append(occ)
    out = RenderedDocument(texts=[])
    pseudonyms: dict[str, str | None] = {}
    column_rules: dict = {}
    for index, fragment in enumerate(nd.fragments):
        text, cursor, parts, spans = fragment.text, 0, [], []
        for occ in sorted(by_fragment.get(index, []), key=lambda o: o.text_start):
            if occ.text_start < cursor:
                continue  # overlapping mention already replaced
            value = text[occ.text_start:occ.text_end]
            transformation, params = _transformation(session, occ, rules, column_rules)
            pseudonym = fake = None
            if transformation == "token" and occ.entity_id:
                if occ.entity_id not in pseudonyms:
                    pseudonyms[occ.entity_id] = mappings.pseudonym_for(session, session.get(Entity, occ.entity_id))
                pseudonym = pseudonyms[occ.entity_id]
            if transformation == "fake" and occ.entity_id and keys is not None:
                fake = structured_render.fake_for(session, keys, occ, language)
            if transformation == "scale" and "factor" not in params and keys is not None:
                params = {**params, "factor": structured_render.factor(session, keys, occ)}
            rep = render(occ.category, value, transformation, pseudonym=pseudonym, secret=occ.secret,
                         shift_days=shift_days, params=params, fake=fake)
            out.strategies[rep.strategy] += 1
            if rep.strategy == "fake":
                out.generated.add(rep.text)
            if rep.strategy == "keep":
                out.kept.add(value)
                out.kept_categories[occ.category] += 1
            else:
                out.protected.add((occ.category, value))
                spans.append((occ.text_start, occ.text_end, rep.text))
            parts += [text[cursor:occ.text_start], rep.text]
            cursor = occ.text_end
        parts.append(text[cursor:])
        out.texts.append("".join(parts))
        out.spans.append(spans)
    return out


def _transformation(session: Session, occ: EntityOccurrence, rules: dict, cache: dict) -> tuple[str, dict]:
    if occ.decision == "keep":
        return "keep", {}
    if occ.decision != "transform" and occ.entity_id:
        entity = session.get(Entity, occ.entity_id)
        if entity is not None and entity.review_status == "keep":
            return "keep", {}
    rule = structured_render.column_rule(session, occ, cache)
    if rule is not None:  # structured data: the column decides
        return rule.transformation, dict(rule.params or {})
    transformation = rules.get(occ.category, {}).get("transformation", "token")
    if occ.decision == "transform" and transformation == "keep":
        return ("token" if occ.entity_id else "delete"), {}
    return transformation, {}
