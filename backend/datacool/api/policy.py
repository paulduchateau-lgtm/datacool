"""A project's privacy policy: read, change (versioned), history."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from datacool.api.deps import require_auth
from datacool.api.errors import ApiError
from datacool.db import get_session
from datacool.policies import service

router = APIRouter(prefix="/api/v1/projects/{project_id}/policy", dependencies=[Depends(require_auth)])


class PolicyOut(BaseModel):
    slug: str
    name: str
    version: int
    human_review_required: bool
    rules: dict
    ner: dict


class PolicyIn(BaseModel):
    rules: dict[str, dict]
    ner: dict
    human_review_required: bool | None = None


class PolicyUpdated(BaseModel):
    version: int
    redetection_needed: bool = Field(description="Detection changed: re-run it with POST /process?redetect=true.")
    categories_left_in_clear: list[str] = Field(description="Categories that were protected and are now kept.")


class PolicyVersionOut(BaseModel):
    version: int
    human_review_required: bool
    rules: dict
    ner: dict
    actor_id: str | None
    created_at: datetime


@router.get("", response_model=PolicyOut)
def show(project_id: str, s: Session = Depends(get_session)):
    return _policy(s, project_id)


@router.put("", response_model=PolicyUpdated)
def update(project_id: str, body: PolicyIn, s: Session = Depends(get_session)):
    _policy(s, project_id)
    try:
        return service.update(s, project_id, body.rules, body.ner, body.human_review_required)
    except service.PolicyError as exc:
        raise ApiError("invalid_policy", details={"problems": exc.problems}) from exc


@router.get("/versions", response_model=list[PolicyVersionOut])
def versions(project_id: str, s: Session = Depends(get_session)):
    _policy(s, project_id)
    return service.history(s, project_id)


def _policy(s: Session, project_id: str):  # type: ignore[no-untyped-def]
    from datacool.projects.service import ProjectNotFound

    try:
        return service.project_policy(s, project_id)
    except ProjectNotFound as exc:
        raise ApiError("project_not_found") from exc
