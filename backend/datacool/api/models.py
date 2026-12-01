"""Obtaining the detection model in the Mac application (ADR 0024). Admin
scope; refused in server mode, where the model comes with the image and the
container has no outgoing route (ADR 0005)."""

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel

from datacool.api.deps import ctx, require_auth
from datacool.api.errors import ApiError
from datacool.config import Mode
from datacool.context import AppContext
from datacool.ner.installer import Installer, get_installer

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_auth)])


class ModelInstallOut(BaseModel):
    name: str
    # absent | downloading | importing | verifying | installed | failed
    state: str
    received: int
    total: int
    error: str | None
    source_host: str


def _installer(app: AppContext, name: str) -> Installer:
    if app.settings.mode is not Mode.MAC:
        raise ApiError("model_install_mac_only")
    installer = get_installer(app.settings.model_root, name)
    if installer is None:
        raise ApiError("model_not_found")
    return installer


def _out(installer: Installer) -> ModelInstallOut:
    st = installer.status()
    host = installer.spec.url.split("/")[2]
    return ModelInstallOut(name=installer.name, state=st.state, received=st.received, total=st.total,
                           error=st.error, source_host=host)


@router.get("/models/{name}", response_model=ModelInstallOut)
def show(name: str, app: AppContext = Depends(ctx)) -> ModelInstallOut:
    return _out(_installer(app, name))


@router.post("/models/{name}/download", response_model=ModelInstallOut, status_code=status.HTTP_202_ACCEPTED)
def download(name: str, app: AppContext = Depends(ctx)) -> ModelInstallOut:
    """The only outgoing connection of Datacool, on the user's request."""
    installer = _installer(app, name)
    if installer.busy():
        raise ApiError("model_install_busy")
    installer.start_download()
    return _out(installer)


@router.post("/models/{name}/cancel", response_model=ModelInstallOut, status_code=status.HTTP_202_ACCEPTED)
def cancel(name: str, app: AppContext = Depends(ctx)) -> ModelInstallOut:
    installer = _installer(app, name)
    installer.cancel()
    return _out(installer)


@router.post("/models/{name}/import", response_model=ModelInstallOut, status_code=status.HTTP_202_ACCEPTED,
             openapi_extra={"requestBody": {"required": True,
                                            "content": {"application/octet-stream": {"schema": {"type": "string",
                                                                                                 "format": "binary"}}}}})
async def import_archive(name: str, request: Request, app: AppContext = Depends(ctx)) -> ModelInstallOut:
    """The archive file itself as the request body, streamed to disk, then
    checked like a download (size, SHA-256, safe extraction)."""
    installer = _installer(app, name)
    if installer.busy():
        raise ApiError("model_install_busy")
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) != installer.spec.size:
        raise ApiError("archive_size_mismatch")
    path = installer.begin_import()
    received = 0
    try:
        with path.open("wb") as out:
            async for chunk in request.stream():
                received += len(chunk)
                if received > installer.spec.size:
                    raise ApiError("archive_size_mismatch")
                out.write(chunk)
                installer.import_progress(received)
    except ApiError as exc:
        installer.import_failed(exc.code)
        raise
    except Exception:
        installer.import_failed("import_interrupted")
        raise ApiError("import_interrupted") from None
    installer.finish_import()
    return _out(installer)
