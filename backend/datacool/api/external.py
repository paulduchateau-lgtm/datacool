"""Entities identified by a client application's own ids."""

from fastapi import APIRouter, Depends, Path, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from datacool.api.deps import ctx, require_auth
from datacool.api.errors import ApiError
from datacool.api.projects import _project
from datacool.context import AppContext
from datacool.db import get_session
from datacool.entity_resolution import external
from datacool.entity_resolution.models import Entity
from datacool.entity_resolution.service import canonical
from datacool.policies.templates import CATEGORIES
from datacool.vault import mappings

router = APIRouter(prefix="/api/v1/projects/{project_id}/entities/external", dependencies=[Depends(require_auth)])
Source = Path(pattern=r"^[a-z0-9][a-z0-9_.-]{0,31}$")
ExternalId = Path(pattern=r"^[A-Za-z0-9_.:@-]{1,200}$")


class ExternalIn(BaseModel):
    category: str = Field(pattern="^(" + "|".join(CATEGORIES) + ")$")
    value: str = Field(min_length=2, max_length=200)
    aliases: list[str] = Field(default_factory=list, max_length=50)


class ExternalOut(BaseModel):
    entity_id: str
    pseudonym: str
    created: bool
    renamed: bool
    homonym_of: str | None = Field(description="Set when another entity has the same value: "
                                               "text mentions of it cannot be attributed automatically.")
    aliases_added: int
    alias_conflicts: int


@router.put("/{source}/{external_id}", response_model=ExternalOut)
def upsert(project_id: str, body: ExternalIn, source: str = Source, external_id: str = ExternalId,
           s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    try:
        result = external.upsert(s, app.vault.project_keys(s, project_id), source, external_id,
                                 body.category, body.value, body.aliases)
    except external.ExternalError as exc:
        raise ApiError(exc.code) from exc
    return vars(result)


@router.get("/{source}/{external_id}")
def show(project_id: str, source: str = Source, external_id: str = ExternalId,
         s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    keys = app.vault.project_keys(s, project_id)
    ref = external.find_ref(s, keys, source, external_id)
    if ref is None:
        raise ApiError("entity_not_found")
    entity = s.get(Entity, ref.entity_id)
    return {"entity_id": entity.id, "category": entity.entity_type, "value": canonical(keys, entity),
            "pseudonym": mappings.pseudonym_for(s, entity)}


@router.delete("/{source}/{external_id}", status_code=status.HTTP_204_NO_CONTENT)
def detach(project_id: str, source: str = Source, external_id: str = ExternalId,
           s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    try:
        external.detach(s, app.vault.project_keys(s, project_id), source, external_id)
    except external.ExternalError as exc:
        raise ApiError(exc.code) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
