from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from datacool.audit import service as audit
from datacool.context import AppContext
from datacool.documents.models import Document
from datacool.policies.models import Policy
from datacool.projects.models import Project


class ProjectNotFound(LookupError):
    pass


@dataclass
class ProjectView:
    id: str
    name: str
    description: str | None
    language: str
    default_policy_id: str | None
    retention_days: int | None
    document_count: int
    created_at: datetime
    is_default: bool = False


def create_project(
    session: Session,
    ctx: AppContext,
    *,
    name: str,
    description: str | None,
    language: str,
    policy_slug: str,
    retention_days: int | None,
    is_default: bool = False,
) -> Project:
    policy = session.scalars(select(Policy).where(Policy.slug == policy_slug, Policy.project_id.is_(None))).first()
    if policy is None:
        raise ValueError("Politique inconnue.")
    project = Project(language=language, retention_days=retention_days, name_enc=b"", is_default=is_default or None)
    session.add(project)
    session.flush()  # assigns id
    project.name_enc = ctx.vault.seal_meta(name, project_id=project.id, field="name")
    if description:
        project.description_enc = ctx.vault.seal_meta(description, project_id=project.id, field="description")
    # Each project gets its own copy of the template: editing it never changes other projects.
    own = Policy(
        project_id=project.id,
        slug=policy.slug,
        name=policy.name,
        human_review_required=policy.human_review_required,
        rules=dict(policy.rules),
        ner=dict(policy.ner or {}),
    )
    session.add(own)
    session.flush()
    project.default_policy_id = own.id
    from datacool.policies.service import snapshot

    snapshot(session, own)
    ctx.vault.create_project_keys(session, project.id)
    audit.record(session, "project.created", project_id=project.id, object_type="project",
                 object_id=project.id, policy=policy.slug, language=language, default=bool(is_default))
    session.commit()
    return project


def view(session: Session, ctx: AppContext, project: Project) -> ProjectView:
    count = len(session.scalars(select(Document.id).where(Document.project_id == project.id)).all())
    return ProjectView(
        id=project.id,
        name=ctx.vault.open_meta(project.name_enc, project_id=project.id, field="name"),
        description=(
            ctx.vault.open_meta(project.description_enc, project_id=project.id, field="description")
            if project.description_enc
            else None
        ),
        language=project.language,
        default_policy_id=project.default_policy_id,
        retention_days=project.retention_days,
        document_count=count,
        created_at=project.created_at,
        is_default=bool(project.is_default),
    )


DEFAULT_POLICY = "juridique-standard"


def default_project(session: Session, ctx: AppContext, *, name: str, language: str) -> tuple[Project, bool]:
    """The project that receives documents dropped without choosing one,
    created on first use (``name`` comes from the interface's language).
    Returns (project, created). Deleting it is allowed: the next drop
    creates a new one."""
    existing = session.scalars(select(Project).where(Project.is_default.is_(True))).first()
    if existing is not None:
        return existing, False
    try:
        return create_project(session, ctx, name=name, description=None, language=language,
                              policy_slug=DEFAULT_POLICY, retention_days=None, is_default=True), True
    except IntegrityError:  # created meanwhile by another request
        session.rollback()
        return session.scalars(select(Project).where(Project.is_default.is_(True))).one(), False


def get_project(session: Session, project_id: str) -> Project:
    project = session.get(Project, project_id)
    if project is None:
        raise ProjectNotFound(project_id)
    return project


def list_projects(session: Session) -> list[Project]:
    return list(session.scalars(select(Project).order_by(Project.created_at.desc())))


def delete_project(session: Session, ctx: AppContext, project_id: str) -> None:
    """Deletes rows, encrypted files and the project keys (crypto-shredding)."""
    get_project(session, project_id)
    ctx.vault.shred_project_keys(session, project_id)
    session.execute(delete(Project).where(Project.id == project_id))
    audit.record(session, "project.deleted", project_id=project_id, object_type="project", object_id=project_id)
    session.commit()
    ctx.blobs.delete_project(project_id)
