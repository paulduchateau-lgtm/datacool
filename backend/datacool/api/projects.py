from datetime import datetime

from fastapi import APIRouter, Depends, Request, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.api.errors import ApiError
from datacool.api.deps import ctx, require_auth
from datacool.context import AppContext
from datacool.db import get_session
from datacool.documents import service as documents
from datacool.policies.models import Policy
from datacool.projects import service as projects

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_auth)])


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    language: str = Field(default="fr", pattern="^(fr|en)$")
    policy: str = "juridique-standard"
    retention_days: int | None = Field(default=None, ge=1, le=3650)


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str | None
    language: str
    default_policy_id: str | None
    retention_days: int | None
    document_count: int
    created_at: datetime
    is_default: bool = False


class DefaultProjectIn(BaseModel):
    # Name used only if the default project does not exist yet (interface language).
    name: str = Field(min_length=1, max_length=200)
    language: str = Field(default="fr", pattern="^(fr|en)$")


class DocumentOut(BaseModel):
    id: str
    filename: str
    mime_type: str | None
    size_bytes: int
    status: str
    rejection_reason: str | None
    duplicate_of: str | None
    created_at: datetime


class PolicyOut(BaseModel):
    id: str
    slug: str
    name: str
    human_review_required: bool
    rules: dict


@router.get("/policies/templates", response_model=list[PolicyOut])
def list_templates(s: Session = Depends(get_session)):
    return s.scalars(select(Policy).where(Policy.project_id.is_(None))).all()


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create(body: ProjectIn, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    try:
        p = projects.create_project(s, app, name=body.name, description=body.description,
                                    language=body.language, policy_slug=body.policy,
                                    retention_days=body.retention_days)
    except ValueError as exc:
        raise ApiError("unknown_policy") from exc
    return projects.view(s, app, p)


@router.post("/projects/default", response_model=ProjectOut, status_code=status.HTTP_200_OK,
             responses={201: {"model": ProjectOut, "description": "Projet par défaut créé"}})
def default(body: DefaultProjectIn, response: Response, s: Session = Depends(get_session),
            app: AppContext = Depends(ctx)):
    """Project receiving documents dropped without choosing one ("Mes documents").
    Created on first call (201), returned as is afterwards (200)."""
    p, created = projects.default_project(s, app, name=body.name, language=body.language)
    if created:
        response.status_code = status.HTTP_201_CREATED
    return projects.view(s, app, p)


@router.get("/projects", response_model=list[ProjectOut])
def index(request: Request, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    actor = request.state.actor
    return [projects.view(s, app, p) for p in projects.list_projects(s) if actor.sees(p.id)]


@router.get("/projects/{project_id}", response_model=ProjectOut)
def show(project_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    return projects.view(s, app, _project(s, project_id))


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def destroy(project_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    projects.delete_project(s, app, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/projects/{project_id}/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload(project_id: str, file: UploadFile, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    data = await file.read(app.settings.max_upload_bytes + 1)
    try:
        doc = documents.import_document(s, app, project_id, file.filename or "sans-nom", data)
    except documents.UploadTooLarge as exc:
        raise ApiError("upload_too_large") from exc
    return next(v for v in documents.list_documents(s, app, project_id) if v.id == doc.id)


@router.get("/projects/{project_id}/documents", response_model=list[DocumentOut])
def list_docs(project_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    return documents.list_documents(s, app, project_id)


@router.delete("/projects/{project_id}/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_doc(project_id: str, document_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    try:
        documents.delete_document(s, app, project_id, document_id)
    except LookupError as exc:
        raise ApiError("document_not_found") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _project(s: Session, project_id: str):
    try:
        return projects.get_project(s, project_id)
    except projects.ProjectNotFound as exc:
        raise ApiError("project_not_found") from exc
