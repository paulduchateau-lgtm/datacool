"""Export batch: render, check, package. Ready files are exported without
waiting for the others; a file that fails the check is held back and goes
into exception."""

import io
import os
import re
import zipfile
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.context import AppContext
from datacool.documents import extraction_store
from datacool.documents.models import Document, DocumentStatus
from datacool.entity_resolution.models import Entity
from datacool.entity_resolution.service import canonical
from datacool.documents.service import read_original
from datacool.exports import control, markdown, original, structured_out
from datacool.exports.models import Export
from datacool.exports.render import render_document
from datacool.policies.models import Policy
from datacool.ner import service as ner_service
from datacool.processing.pipeline import project_ner, project_rules
from datacool.projects.service import get_project
from datacool.recognizers.consolidate import detect
from datacool.transformations.dates import offset_days
from datacool.validation.models import ValidationResult
from datacool.validation.service import refresh_status
from datacool.vault import mappings

EXPORT = "export"
# "original": each file in its own format when a rewriter exists (DOCX, text),
# Markdown otherwise; structured files always keep theirs.
FORMATS = {"md", "txt", "original"}


class ExportError(ValueError):
    pass


def create_export(session: Session, ctx: AppContext, project_id: str, fmt: str,
                  document_ids: list[str] | None = None, destination: Path | None = None) -> Export:
    if fmt not in FORMATS:
        raise ExportError("unsupported_format")
    project = get_project(session, project_id)
    keys = ctx.vault.project_keys(session, project_id)
    rules = project_rules(session, project)
    shift_days = offset_days(keys.lookup)
    entity_values = {(e.entity_type, canonical(keys, e)) for e in session.scalars(
        select(Entity).where(Entity.project_id == project_id, Entity.review_status != "keep"))}
    query = select(Document).where(Document.project_id == project_id, Document.status == DocumentStatus.READY,
                                   Document.excluded.is_(False)).order_by(Document.created_at)
    docs = [d for d in session.scalars(query) if document_ids is None or d.id in document_ids]
    ner_config = project_ner(session, project)
    if ner_service.required(rules, ner_config):
        # Defense in depth: never transmit a document detected without the required engine.
        model = ner_service.engine_label(ner_config)
        docs = [d for d in docs if model in (d.detection_engines or "").split(",")]
    files, report_docs, versions = [], [], {}
    for n, doc in enumerate(docs, start=1):
        nd = extraction_store.load(ctx, keys, doc)
        rendered = render_document(session, doc, nd, rules, shift_days, keys=keys, language=project.language)
        structured = (nd.structure or {}).get("kind") in structured_out.EXTENSIONS
        rewritten = None
        if fmt == "original" and not structured and original.supported(doc.mime_type):
            rewritten = original.build(doc.mime_type, read_original(session, ctx, doc), nd, rendered.texts,
                                       rendered.spans, (project.language,))
        if structured:
            output = "\n".join(rendered.texts)
        elif rewritten is not None:
            output = rewritten.text
        else:
            output = markdown.assemble(nd.fragments, rendered.texts, "md" if fmt == "original" else fmt)
        accepted = {r.check_code for r in session.scalars(select(ValidationResult).where(
            ValidationResult.document_id == doc.id, ValidationResult.resolution == "accept_as_is"))}
        protected = rendered.protected | entity_values
        issues = control.check(output, protected, rendered.kept, rules, accepted, rendered.generated)
        if rewritten is not None and rewritten.raw is not None:
            issues = control._merge(issues + control.known_values(rewritten.raw, protected, rendered.kept,
                                                                  rendered.generated))
        if rewritten is not None and rewritten.redrawn:
            if rewritten.visual is None:  # no OCR engine: the pixels cannot be re-read
                issues.append(("visual_check_unavailable", "warning", {}))
            else:  # what a reader would still see on the redrawn pages
                issues = control._merge(issues + control.known_values(rewritten.visual, protected, rendered.kept,
                                                                      rendered.generated))
        blocking = [i for i in issues if i[1] == "blocking"]
        entry = {"document_id": doc.id, "included": not blocking, "strategies": dict(rendered.strategies),
                 "kept": dict(rendered.kept_categories), "checks": [{"code": c, "severity": s, **d} for c, s, d in issues]}
        report_docs.append(entry)
        if blocking:
            for code, severity, details in blocking:
                session.add(ValidationResult(project_id=project_id, document_id=doc.id, check_code=code,
                                             severity=severity, details=details))
            session.flush()
            refresh_status(session, doc)
            continue
        versions[doc.id] = doc.extraction_version or 0
        if structured:
            data, neutralised = structured_out.build(nd, rendered.texts, read_original(session, ctx, doc))
            entry["formulas_neutralised"] = neutralised
            name = _safe_name(n, _filename(session, ctx, keys, doc), structured_out.EXTENSIONS[nd.structure["kind"]])
            files.append((name, data))
            continue
        if rewritten is not None:
            files.append((_safe_name(n, _filename(session, ctx, keys, doc), rewritten.extension), rewritten.data))
            continue
        name = _safe_name(n, _filename(session, ctx, keys, doc), "md" if fmt == "original" else fmt)
        files.append((name, output.encode()))
    policy = session.get(Policy, project.default_policy_id)
    export = Export(project_id=project_id, policy_version=policy.version if policy else 0,
                    mapping_version=mappings.freeze(session, project_id), document_versions=versions, format=fmt,
                    validation_status=_status(len(files), len(docs)), file_count=len(files),
                    report={"documents": report_docs, "date_shift": rules.get("DATE", {}).get("transformation") == "shift"})
    if files:
        export.blob_ref = ctx.blobs.put(keys, _zip(files), kind=EXPORT)
    session.add(export)
    session.flush()
    if destination is not None and files:
        _write(destination, files)
    audit.record(session, "export.created", project_id=project_id, object_type="export", object_id=export.id,
                 format=fmt, files=len(files), held_back=len(docs) - len(files),
                 mapping_version=export.mapping_version, to_folder=destination is not None)
    session.commit()
    return export


def archive(session: Session, ctx: AppContext, export: Export) -> bytes:
    if not export.blob_ref:
        raise LookupError("empty_export")
    return ctx.blobs.get(ctx.vault.project_keys(session, export.project_id), export.blob_ref, kind=EXPORT)


def single_file(session: Session, ctx: AppContext, export: Export) -> tuple[str, bytes]:
    """(name, bytes) of an export holding exactly one file. The "01_" order
    prefix is dropped: the name is the protected stem plus the extension."""
    with zipfile.ZipFile(io.BytesIO(archive(session, ctx, export))) as zf:
        names = zf.namelist()
        if len(names) != 1:
            raise LookupError("not_single")
        return re.sub(r"^\d+_", "", names[0]), zf.read(names[0])


def _status(exported: int, total: int) -> str:
    return "passed" if exported == total else ("partial" if exported else "blocked")


def _filename(session: Session, ctx: AppContext, keys, doc: Document) -> str:  # type: ignore[no-untyped-def]
    """File names can carry names too: their detected parts are replaced by
    the category code."""
    name = ctx.vault.open(keys, doc.filename_enc, kind="document", object_id=doc.id, field="filename")
    stem = Path(name).stem.replace("_", " ")
    for span in reversed(detect(stem)):
        stem = stem[:span.start] + span.category + stem[span.end:]
    return stem


def _safe_name(n: int, stem: str, fmt: str) -> str:
    clean = re.sub(r"[^\w\- ]", "", stem, flags=re.UNICODE).strip().replace(" ", "_")[:80] or "document"
    return f"{n:02d}_{clean}.{fmt}"


def _zip(files: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files:
            zf.writestr(zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0)), data)
    return buf.getvalue()


def _write(destination: Path, files: list[tuple[str, bytes]]) -> None:
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    for name, data in files:
        path = destination / name
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
