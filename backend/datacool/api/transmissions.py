"""Text transmissions and their restoration."""

from datetime import datetime

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from datacool.api.deps import ctx, require_auth
from datacool.api.errors import ApiError
from datacool.api.projects import _project
from datacool.context import AppContext
from datacool.db import get_session
from datacool.restoration.service import restore_text
from datacool.transformations.dates import offset_days
from datacool.transmissions import service
from datacool.transmissions.models import Transmission

router = APIRouter(prefix="/api/v1/projects/{project_id}/transmissions", dependencies=[Depends(require_auth)])
_CODE = r"^[A-Za-z0-9_.:-]{1,64}$"


class TransmissionIn(BaseModel):
    # The service enforces MAX_CHARACTERS (413 text_too_large); this bound only caps the request.
    text: str = Field(min_length=1, max_length=2_000_000)
    language: str | None = Field(default=None, pattern="^(fr|en)$")
    # Correlation codes chosen by the client (conversation id...). Never content.
    context: dict[str, str] = Field(default_factory=dict, max_length=8)

    @field_validator("context")
    @classmethod
    def _codes_only(cls, value: dict[str, str]) -> dict[str, str]:
        import re

        if any(not re.match(_CODE, k) or not re.match(_CODE, v) for k, v in value.items()):
            raise ValueError("context: codes only")
        return value


class TransmissionOut(BaseModel):
    transmission_id: str
    text: str
    mapping_version: int
    policy_version: int
    engines: list[str]
    checks: list[dict]
    entities: list[dict]


class TransmissionMeta(BaseModel):
    id: str
    status: str
    policy_version: int
    mapping_version: int | None
    engines: str
    report: dict
    context: dict
    created_at: datetime


class RestoreIn(BaseModel):
    text: str = Field(max_length=2_000_000)
    accept_altered: bool = False


@router.post("", response_model=TransmissionOut, status_code=status.HTTP_201_CREATED)
def transmit(project_id: str, body: TransmissionIn, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    try:
        result = service.transmit(s, app, project_id, body.text, language=body.language, context=body.context)
    except service.TransmissionRefused as exc:
        raise ApiError(exc.code, details={"transmission_id": exc.transmission_id, **exc.details}) from exc
    t = result.transmission
    return TransmissionOut(transmission_id=t.id, text=result.text, mapping_version=t.mapping_version or 0,
                           policy_version=t.policy_version, engines=t.engines.split(","), checks=result.checks,
                           entities=result.entities)


@router.get("/{transmission_id}", response_model=TransmissionMeta)
def show(project_id: str, transmission_id: str, s: Session = Depends(get_session)):
    return _transmission(s, project_id, transmission_id)


@router.post("/{transmission_id}/restore")
def restore(project_id: str, transmission_id: str, body: RestoreIn, s: Session = Depends(get_session),
            app: AppContext = Depends(ctx)):
    t = _transmission(s, project_id, transmission_id)
    if t.status != "passed" or t.mapping_version is None:
        raise ApiError("transmission_not_restorable")
    keys = app.vault.project_keys(s, project_id)
    result = restore_text(s, keys, body.text, t.mapping_version,
                          shift_days=offset_days(keys.lookup) if t.date_shift else None,
                          accept_altered=body.accept_altered)
    from datacool.api.exports import _audit_restore

    _audit_restore(s, project_id, t.id, result)
    return {"text": result.text, "replaced": result.replaced, "issues": [vars(i) for i in result.issues]}


def _transmission(s: Session, project_id: str, transmission_id: str) -> Transmission:
    _project(s, project_id)
    t = s.get(Transmission, transmission_id)
    if t is None or t.project_id != project_id:
        raise ApiError("transmission_not_found")
    return t
