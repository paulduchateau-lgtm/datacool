"""Columns of structured documents (rules per column) and join groups."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from datacool.api.deps import ctx, require_auth
from datacool.api.errors import ApiError
from datacool.api.projects import _project
from datacool.context import AppContext
from datacool.db import get_session
from datacool.policies.templates import CATEGORIES
from datacool.structured import groups
from datacool.structured import service as columns

router = APIRouter(prefix="/api/v1/projects/{project_id}", dependencies=[Depends(require_auth)])
CATEGORY = "^(" + "|".join(CATEGORIES) + ")$"


class RuleIn(BaseModel):
    category: str | None = Field(default=None, pattern=CATEGORY)
    role: str | None = Field(default=None, pattern="^(first_name|last_name|person_key|free_text|detect|secret)$")
    transformation: str = Field(pattern="^[a-z]{3,12}$")
    params: dict = Field(default_factory=dict)
    scope: str = Field(default="column", pattern="^(column|document|project)$")


class Member(BaseModel):
    document_id: str = Field(pattern="^[0-9a-f]{32}$")
    column_id: str = Field(pattern="^[0-9a-f]{32}$")


class GroupIn(BaseModel):
    members: list[Member] = Field(min_length=2, max_length=20)
    category: str = Field(pattern=CATEGORY)
    transformation: str = Field(pattern="^(token|fake|delete|keep)$")


@router.get("/documents/{document_id}/columns")
def list_columns(project_id: str, document_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    return columns.view(s, app, _doc(s, project_id, document_id))


@router.get("/documents/{document_id}/preview")
def preview(project_id: str, document_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    """First rows, original and protected, for the column grid."""
    _project(s, project_id)
    return columns.preview(s, app, _doc(s, project_id, document_id))


@router.put("/documents/{document_id}/columns/{column_id}")
def set_column_rule(project_id: str, document_id: str, column_id: str, body: RuleIn,
                    s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    doc = _doc(s, project_id, document_id)
    try:
        affected = columns.set_rule(s, app, doc, column_id, category=body.category, role=body.role,
                                    transformation=body.transformation, params=body.params, scope=body.scope)
    except LookupError as exc:
        raise ApiError("column_not_found") from exc
    except columns.ColumnError as exc:
        raise ApiError("invalid_column_rule", details={"reason": exc.code}) from exc
    return {"documents_to_process": affected}


@router.get("/column-groups/suggestions")
def group_suggestions(project_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    return groups.suggestions(s, app, project_id)


@router.post("/column-groups", status_code=status.HTTP_201_CREATED)
def create_group(project_id: str, body: GroupIn, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    try:
        group_id, affected = groups.create(s, app, project_id, [m.model_dump() for m in body.members],
                                           body.category, body.transformation)
    except LookupError as exc:
        raise ApiError("column_not_found") from exc
    except columns.ColumnError as exc:
        raise ApiError("invalid_column_rule", details={"reason": exc.code}) from exc
    return {"group_id": group_id, "documents_to_process": affected}


def _doc(s: Session, project_id: str, document_id: str):  # type: ignore[no-untyped-def]
    try:
        return columns.structured_doc(s, project_id, document_id)
    except LookupError as exc:
        raise ApiError("document_not_found") from exc
    except columns.ColumnError as exc:
        raise ApiError("not_structured") from exc
