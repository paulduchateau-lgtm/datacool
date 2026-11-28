"""Columns of a structured document: view (profile, rule, before/after
samples) and change of rule with its scope (column, document, project)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.context import AppContext
from datacool.documents import extraction_store
from datacool.documents.models import Document, DocumentStatus
from datacool.exports.render import render_document
from datacool.extraction.registry import STRUCTURED
from datacool.processing.pipeline import project_rules
from datacool.projects.service import get_project
from datacool.structured.models import ColumnRule
from datacool.structured.rules import NUMERIC, TRANSFORMATIONS, effective_rules, header_digest, scope_of, seal_header
from datacool.transformations.dates import offset_days
from datacool.transformations.fake import FAKEABLE
from datacool.transformations.numbers import IMPACT

SAMPLES = 5


class ColumnError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def structured_doc(session: Session, project_id: str, document_id: str) -> Document:
    doc = session.get(Document, document_id)
    if doc is None or doc.project_id != project_id:
        raise LookupError(document_id)
    if doc.mime_type not in STRUCTURED or not doc.extraction_ref:
        raise ColumnError("not_structured")
    return doc


def view(session: Session, app: AppContext, doc: Document) -> list[dict]:
    keys = app.vault.project_keys(session, doc.project_id)
    project = get_project(session, doc.project_id)
    nd = extraction_store.load(app, keys, doc)
    policy = project_rules(session, project)
    rendered = render_document(session, doc, nd, policy, offset_days(keys.lookup), keys=keys, language=project.language)
    out = []
    for e in effective_rules(session, keys, doc, nd, policy, persist=False):
        p, r = e.profile, e.rule
        samples = [i for i in p.cells if nd.fragments[i].text.strip()][:SAMPLES]
        out.append({
            "column_id": e.column_id, "sheet": p.sheet, "header": p.column_key, "index": p.index,
            "types": dict(p.types), "cells": len(p.cells), "distinct": p.distinct, "empty": p.empty,
            "category": r.category, "role": r.role, "transformation": r.transformation, "params": r.params or {},
            "scope": scope_of(r), "group_id": r.group_id, "evidence": p.evidence,
            "impact": IMPACT.get(r.transformation),
            "samples": [{"original": nd.fragments[i].text, "protected": rendered.texts[i]} for i in samples],
        })
    session.rollback()  # the preview must not leave anything behind (e.g. a fake value)
    return out


def preview(session: Session, app: AppContext, doc: Document, limit: int = 20) -> dict:
    """First rows of each sheet, original and protected (screen 06 grid).
    JSON files have no grid: their columns are the key paths."""
    keys = app.vault.project_keys(session, doc.project_id)
    project = get_project(session, doc.project_id)
    nd = extraction_store.load(app, keys, doc)
    rendered = render_document(session, doc, nd, project_rules(session, project), offset_days(keys.lookup),
                               keys=keys, language=project.language)
    sheets: dict = {}
    for i, f in enumerate(nd.fragments):
        if f.kind not in ("header", "table_cell"):
            continue
        sheet = sheets.setdefault(f.table, {"name": f.sheet or "", "headers": {}, "rows": {}})
        if f.kind == "header":
            sheet["headers"][f.column] = f.text
        elif f.row <= limit:
            row = sheet["rows"].setdefault(f.row, {})
            row[f.column] = (f.text, rendered.texts[i])
    session.rollback()
    out = []
    for sheet in sheets.values():
        width = max(sheet["headers"], default=-1) + 1
        rows = [{"original": [r.get(c, ("", ""))[0] for c in range(width)],
                 "protected": [r.get(c, ("", ""))[1] for c in range(width)]} for _, r in sorted(sheet["rows"].items())]
        out.append({"name": sheet["name"], "headers": [sheet["headers"].get(c, "") for c in range(width)],
                    "rows": rows})
    return {"kind": (nd.structure or {}).get("kind"), "sheets": out}


def set_rule(session: Session, app: AppContext, doc: Document, column_id: str, *, category: str | None,
             role: str | None, transformation: str, params: dict, scope: str) -> int:
    """Store a person's rule; documents it applies to go back to detection.
    Returns the number of documents to process again."""
    keys = app.vault.project_keys(session, doc.project_id)
    nd = extraction_store.load(app, keys, doc)
    project = get_project(session, doc.project_id)
    target = next((e for e in effective_rules(session, keys, doc, nd, project_rules(session, project), persist=False)
                   if e.column_id == column_id), None)
    if target is None:
        raise LookupError(column_id)
    _validate(target.profile, category, role, transformation, params)
    hd = header_digest(keys, target.profile.column_key)
    where = {"column": (ColumnRule.document_id == doc.id, ColumnRule.sheet_digest == column_id),
             "document": (ColumnRule.document_id == doc.id, ColumnRule.sheet_digest.is_(None),
                          ColumnRule.header_digest == hd),
             "project": (ColumnRule.document_id.is_(None), ColumnRule.header_digest == hd)}[scope]
    rule = session.scalars(select(ColumnRule).where(ColumnRule.project_id == doc.project_id,
                                                    ColumnRule.origin != "auto", *where)).first()
    if rule is None:
        rule = ColumnRule(project_id=doc.project_id, document_id=None if scope == "project" else doc.id,
                          sheet_digest=column_id if scope == "column" else None, header_digest=hd,
                          encrypted_header=b"", origin="user")
        rule.encrypted_header = seal_header(keys, rule, target.profile.column_key)
        session.add(rule)
    rule.category, rule.role, rule.transformation, rule.params = category, role, transformation, params
    affected = _mark(session, doc, scope)
    audit.record(session, "column.rule_set", project_id=doc.project_id, object_type="column_rule", object_id=rule.id,
                 scope=scope, transformation=transformation, documents=affected)
    session.commit()
    return affected


def _validate(profile, category, role, transformation, params) -> None:  # type: ignore[no-untyped-def]
    numeric = profile.types.get("number", 0) + profile.types.get("date", 0) >= 0.5 * max(1, len(profile.cells))
    if transformation not in TRANSFORMATIONS:
        raise ColumnError("unknown_transformation")
    if transformation in NUMERIC and not (numeric or category in ("MNT", "DATE")):
        raise ColumnError("numeric_transformation_on_text")
    if transformation == "range" and category != "MNT":
        raise ColumnError("range_needs_amounts")
    if transformation == "fake" and category not in FAKEABLE:
        raise ColumnError("fake_not_available")
    if transformation == "token" and not category and role not in ("detect", "free_text"):
        raise ColumnError("token_needs_category")
    if transformation == "scale" and "factor" in params and not 0.01 <= float(params["factor"]) <= 100:
        raise ColumnError("factor_out_of_range")
    if transformation == "round" and float(params.get("step", 1000)) <= 0:
        raise ColumnError("step_out_of_range")


def _mark(session: Session, doc: Document, scope: str) -> int:
    query = select(Document).where(Document.project_id == doc.project_id, Document.extraction_ref.is_not(None))
    query = query.where(Document.mime_type.in_(STRUCTURED)) if scope == "project" else query.where(
        Document.id == doc.id)
    docs = [d for d in session.scalars(query) if d.status != DocumentStatus.REJECTED]
    for d in docs:
        d.status = DocumentStatus.PROCESSING
    return len(docs)


