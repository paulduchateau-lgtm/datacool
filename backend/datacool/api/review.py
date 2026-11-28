"""Processing, batch summary, issues and entity registry."""

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.api.errors import ApiError
from datacool.api.deps import ctx, require_auth
from datacool.api.projects import _project
from datacool.context import AppContext
from datacool.db import get_session
from datacool.entity_resolution import actions, views
from datacool.entity_resolution import dictionary as dictionary_service
from datacool.entity_resolution.dictionary import TermRecord
from datacool.entity_resolution.models import DictionaryTerm
from datacool.policies.templates import CATEGORIES
from datacool.processing.summary import summary
from datacool.validation import service as issues
from datacool.vault.service import Vault

router = APIRouter(prefix="/api/v1/projects/{project_id}", dependencies=[Depends(require_auth)])


class Decision(BaseModel):
    action: str = Field(pattern="^[a-z_]{3,32}$")


class MergeIn(BaseModel):
    target_id: str = Field(pattern="^[0-9a-f]{32}$")


class KeepIn(BaseModel):
    kept: bool


class OccurrenceDecision(BaseModel):
    decision: str | None = Field(default=None, pattern="^(keep|transform)$")


class TermIn(BaseModel):
    category: str = Field(pattern="^(" + "|".join(CATEGORIES) + ")$")
    value: str = Field(min_length=2, max_length=200)
    external_id: str | None = Field(default=None, max_length=200)


class TermsIn(BaseModel):
    source: str = Field(default="manual", pattern="^[a-z0-9_.-]{1,32}$")
    terms: list[TermIn] = Field(min_length=1, max_length=10_000)


@router.post("/process", status_code=status.HTTP_202_ACCEPTED)
def process(project_id: str, request: Request, redetect: bool = False, s: Session = Depends(get_session)):
    """``redetect=true`` (after a policy change): detection reruns; merges kept, mention decisions lost."""
    _project(s, project_id)
    if redetect:
        from datacool.processing.redetect import mark_for_redetection

        mark_for_redetection(s, project_id)
    job_id = request.app.state.runner.submit("project.process", project_id=project_id,
                                             payload={"project_id": project_id})
    return {"job_id": job_id}


@router.get("/summary")
def get_summary(project_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    return summary(s, _project(s, project_id), app.settings)


@router.get("/issues")
def list_issues(project_id: str, s: Session = Depends(get_session)):
    _project(s, project_id)
    return [{"id": i.id, "document_id": i.document_id, "code": i.check_code, "severity": i.severity,
             "details": i.details, "actions": sorted(issues.ACTIONS.get(i.check_code, ()))}
            for i in issues.open_issues(s, project_id)]


@router.post("/issues/{issue_id}/resolve", status_code=status.HTTP_204_NO_CONTENT)
def resolve(project_id: str, issue_id: str, body: Decision, s: Session = Depends(get_session)):
    try:
        issues.resolve_issue(s, project_id, issue_id, body.action)
    except LookupError as exc:
        raise ApiError("issue_not_found") from exc
    except ValueError as exc:
        raise ApiError("action_not_allowed") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/entities")
def entities(project_id: str, category: str | None = None, external_source: str | None = None,
             s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    return views.list_entities(s, app.vault.project_keys(s, project_id), category, external_source)


@router.post("/entities/{entity_id}/merge", status_code=status.HTTP_204_NO_CONTENT)
def merge(project_id: str, entity_id: str, body: MergeIn, s: Session = Depends(get_session),
          app: AppContext = Depends(ctx)):
    _decide(lambda: actions.merge(s, app.vault.project_keys(s, project_id), entity_id, body.target_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/entities/{entity_id}/keep", status_code=status.HTTP_204_NO_CONTENT)
def keep(project_id: str, entity_id: str, body: KeepIn, s: Session = Depends(get_session)):
    _decide(lambda: actions.set_entity_kept(s, project_id, entity_id, body.kept))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/suggestions/{suggestion_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
def reject(project_id: str, suggestion_id: str, s: Session = Depends(get_session)):
    _decide(lambda: actions.reject_suggestion(s, project_id, suggestion_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/occurrences/{occurrence_id}/decision", status_code=status.HTTP_204_NO_CONTENT)
def decide(project_id: str, occurrence_id: str, body: OccurrenceDecision, s: Session = Depends(get_session)):
    _decide(lambda: actions.set_occurrence_decision(s, project_id, occurrence_id, body.decision))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/occurrences/{occurrence_id}/split")
def split(project_id: str, occurrence_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    new, original = _decide(lambda: actions.split_occurrence(s, app.vault.project_keys(s, project_id), occurrence_id))
    return {"entity_id": new, "split_from": original}


@router.get("/dictionary")
def dictionary(project_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    keys = app.vault.project_keys(s, project_id)
    return [{"id": t.id, "category": t.category, "source": t.source,
             "value": Vault.open(keys, t.encrypted_value, kind="dictionary", object_id=t.id, field="value")}
            for t in s.scalars(select(DictionaryTerm).where(DictionaryTerm.project_id == project_id))]


@router.post("/dictionary", status_code=status.HTTP_201_CREATED)
def add_terms(project_id: str, body: TermsIn, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    """One or many terms (programmatic feeding). Duplicates are skipped."""
    _project(s, project_id)
    records = [TermRecord(t.category, t.value, t.external_id) for t in body.terms]
    return dictionary_service.import_terms(s, app.vault.project_keys(s, project_id), records, body.source)


def _decide(fn):  # type: ignore[no-untyped-def]
    try:
        return fn()
    except LookupError as exc:
        raise ApiError("entity_not_found") from exc
    except actions.DecisionError as exc:
        raise ApiError("invalid_decision", details={"reason": str(exc)}) from exc
