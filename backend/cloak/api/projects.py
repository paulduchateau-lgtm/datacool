from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from cloak.api.deps import ctx, require_auth
from cloak.context import AppContext
from cloak.db import get_session
from cloak.documents import service as documents
from cloak.policies.models import Policy
from cloak.projects import service as projects

router = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])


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
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    return projects.view(s, app, p)


@router.get("/projects", response_model=list[ProjectOut])
def index(s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    return [projects.view(s, app, p) for p in projects.list_projects(s)]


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
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Fichier trop volumineux.") from exc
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
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document introuvable.") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _project(s: Session, project_id: str):
    try:
        return projects.get_project(s, project_id)
    except projects.ProjectNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Projet introuvable.") from exc
