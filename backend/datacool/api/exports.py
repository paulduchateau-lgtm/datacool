"""Export, download, document preview and restoration."""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.api.errors import ApiError
from datacool.api.deps import ctx, require_auth
from datacool.api.projects import _project
from datacool.audit import service as audit
from datacool.config import Mode
from datacool.context import AppContext
from datacool.db import get_session
from datacool.exports import service as exports
from datacool.exports.models import Export
from datacool.ingestion.sniff import sniff
from datacool.restoration.files import restore_file
from datacool.restoration.service import restore_text
from datacool.processing.pipeline import project_rules
from datacool.projects import service as projects_service
from datacool.transformations.dates import offset_days

router = APIRouter(prefix="/api/v1/projects/{project_id}", dependencies=[Depends(require_auth)])


class ExportIn(BaseModel):
    format: str = Field(default="md", pattern="^(md|txt|original)$")
    document_ids: list[str] | None = None
    # Mac mode only: folder (under the export root) to write files into.
    destination: str | None = Field(default=None, max_length=200, pattern=r"^[\w\- .]+$")


class RestoreIn(BaseModel):
    """Exactly one reference: an export, or a mapping version (e.g. the one
    returned by a transmission)."""

    text: str = Field(max_length=2_000_000)
    export_id: str | None = Field(default=None, pattern="^[0-9a-f]{32}$")
    mapping_version: int | None = Field(default=None, ge=1)
    accept_altered: bool = False


def _export(s: Session, project_id: str, export_id: str) -> Export:
    export = s.get(Export, export_id)
    if export is None or export.project_id != project_id:
        raise ApiError("export_not_found")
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
            raise ApiError("destination_mac_only")
        destination = (app.settings.export_root / body.destination).resolve()
        if app.settings.export_root.resolve() not in (destination, *destination.parents):
            raise ApiError("destination_outside_root")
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
        raise ApiError("export_empty") from exc
    audit.record(s, "export.downloaded", project_id=project_id, object_type="export", object_id=export.id)
    s.commit()
    return Response(data, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="datacool-export-{export.id[:8]}.zip"'})


MEDIA_TYPES = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf", "png": "image/png", "jpg": "image/jpeg", "tiff": "image/tiff",
    "csv": "text/csv; charset=utf-8", "json": "application/json", "md": "text/markdown; charset=utf-8",
    "txt": "text/plain; charset=utf-8",
}


@router.get("/exports/{export_id}/file")
def download_file(project_id: str, export_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    """The file itself, for an export of a single document (no archive)."""
    export = _export(s, project_id, export_id)
    try:
        name, data = exports.single_file(s, app, export)
    except LookupError as exc:
        raise ApiError("export_not_single") from exc
    audit.record(s, "export.downloaded", project_id=project_id, object_type="export", object_id=export.id)
    s.commit()
    extension = name.rsplit(".", 1)[-1]
    return Response(data, media_type=MEDIA_TYPES.get(extension, "application/octet-stream"),
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.post("/restore")
def restore(project_id: str, body: RestoreIn, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    if (body.export_id is None) == (body.mapping_version is None):
        raise ApiError("restore_reference_required")
    keys = app.vault.project_keys(s, project_id)
    if body.export_id:
        export = _export(s, project_id, body.export_id)
        version, shift, ref = export.mapping_version, bool(export.report.get("date_shift")), export.id
    else:
        _project(s, project_id)
        version, ref = body.mapping_version, None
        shift = project_rules(s, projects_service.get_project(s, project_id)).get("DATE", {}).get("transformation") == "shift"
    result = restore_text(s, keys, body.text, version, shift_days=offset_days(keys.lookup) if shift else None,
                          accept_altered=body.accept_altered)
    _audit_restore(s, project_id, ref, result)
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
        raise ApiError("unsupported_format") from exc
    _audit_restore(s, project_id, export.id, result)
    suffix = {"text/markdown": ".md", "text/plain": ".txt", "text/csv": ".csv", "application/json": ".json"}.get(mime, ".docx")
    return Response(out, media_type=mime, headers={
        "Content-Disposition": f'attachment; filename="restaure{suffix}"',
        "X-Datacool-Replaced": str(result.replaced), "X-Datacool-Issues": str(len(result.issues))})


def _audit_restore(s: Session, project_id: str, ref_id: str | None, result) -> None:  # type: ignore[no-untyped-def]
    audit.record(s, "restoration.performed", project_id=project_id, object_type="reference", object_id=ref_id,
                 replaced=result.replaced, issues=len(result.issues))
    s.commit()
