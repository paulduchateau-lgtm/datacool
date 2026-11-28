"""Export, download, document preview and restoration."""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from cloak.api.deps import ctx, require_auth
from cloak.api.projects import _project
from cloak.audit import service as audit
from cloak.config import Mode
from cloak.context import AppContext
from cloak.db import get_session
from cloak.exports import service as exports
from cloak.exports.models import Export
from cloak.ingestion.sniff import sniff
from cloak.restoration.files import restore_file
from cloak.restoration.service import restore_text
from cloak.transformations.dates import offset_days

router = APIRouter(prefix="/api/projects/{project_id}", dependencies=[Depends(require_auth)])


class ExportIn(BaseModel):
    format: str = Field(default="md", pattern="^(md|txt)$")
    document_ids: list[str] | None = None
    # Mac mode only: folder (under the export root) to write files into.
    destination: str | None = Field(default=None, max_length=200, pattern=r"^[\w\- .]+$")


class RestoreIn(BaseModel):
    text: str = Field(max_length=2_000_000)
    export_id: str = Field(pattern="^[0-9a-f]{32}$")
    accept_altered: bool = False


def _export(s: Session, project_id: str, export_id: str) -> Export:
    export = s.get(Export, export_id)
    if export is None or export.project_id != project_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Export introuvable.")
    return export


def _view(e: Export) -> dict:
    return {"id": e.id, "created_at": e.created_at, "format": e.format, "file_count": e.file_count,
            "validation_status": e.validation_status, "mapping_version": e.mapping_version, "report": e.report}


@router.post("/exports", status_code=status.HTTP_201_CREATED)
def create(project_id: str, body: ExportIn, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    destination = None
    if body.destination:
        if app.settings.mode is not Mode.MAC:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Destination locale réservée au mode Mac.")
        destination = (app.settings.export_root / body.destination).resolve()
        if app.settings.export_root.resolve() not in (destination, *destination.parents):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Destination hors du dossier d'export.")
    return _view(exports.create_export(s, app, project_id, body.format, body.document_ids, destination))


@router.get("/exports")
def index(project_id: str, s: Session = Depends(get_session)):
    _project(s, project_id)
    return [_view(e) for e in s.scalars(select(Export).where(Export.project_id == project_id)
                                        .order_by(Export.created_at.desc()))]


@router.get("/exports/{export_id}/download")
def download(project_id: str, export_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    export = _export(s, project_id, export_id)
    try:
        data = exports.archive(s, app, export)
    except LookupError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Export vide.") from exc
    audit.record(s, "export.downloaded", project_id=project_id, object_type="export", object_id=export.id)
    s.commit()
    return Response(data, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="cloak-export-{export.id[:8]}.zip"'})


@router.post("/restore")
def restore(project_id: str, body: RestoreIn, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    export = _export(s, project_id, body.export_id)
    keys = app.vault.project_keys(s, project_id)
    shift = offset_days(keys.lookup) if export.report.get("date_shift") else None
    result = restore_text(s, keys, body.text, export.mapping_version, shift_days=shift,
                          accept_altered=body.accept_altered)
    _audit_restore(s, project_id, export.id, result)
    return {"text": result.text, "replaced": result.replaced,
            "issues": [vars(i) for i in result.issues]}


@router.post("/restore/file")
async def restore_upload(project_id: str, file: UploadFile, export_id: str = Form(pattern="^[0-9a-f]{32}$"),
                         s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    export = _export(s, project_id, export_id)
    data = await file.read(app.settings.max_upload_bytes + 1)
    mime = sniff(data, file.filename or "").mime_type or ""
    keys = app.vault.project_keys(s, project_id)
    shift = offset_days(keys.lookup) if export.report.get("date_shift") else None
    try:
        out, result = restore_file(mime, data, lambda t: restore_text(s, keys, t, export.mapping_version,
                                                                     shift_days=shift))
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Format non pris en charge.") from exc
    _audit_restore(s, project_id, export.id, result)
    suffix = {"text/markdown": ".md", "text/plain": ".txt"}.get(mime, ".docx")
    return Response(out, media_type=mime, headers={
        "Content-Disposition": f'attachment; filename="restaure{suffix}"',
        "X-Cloak-Replaced": str(result.replaced), "X-Cloak-Issues": str(len(result.issues))})


def _audit_restore(s: Session, project_id: str, export_id: str, result) -> None:  # type: ignore[no-untyped-def]
    audit.record(s, "restoration.performed", project_id=project_id, object_type="export", object_id=export_id,
                 replaced=result.replaced, issues=len(result.issues))
    s.commit()
