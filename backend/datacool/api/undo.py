"""Undo routes for routine decisions (see datacool.entity_resolution.undo)."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from datacool.api.deps import ctx, require_auth
from datacool.api.errors import ApiError
from datacool.api.projects import _project
from datacool.context import AppContext
from datacool.db import get_session
from datacool.entity_resolution import undo
from datacool.validation import service as issues

router = APIRouter(prefix="/api/v1/projects/{project_id}", dependencies=[Depends(require_auth)])


@router.post("/entities/{entity_id}/unmerge", status_code=status.HTTP_204_NO_CONTENT)
def unmerge(project_id: str, entity_id: str, s: Session = Depends(get_session), app: AppContext = Depends(ctx)):
    _project(s, project_id)
    _run(lambda: undo.unmerge(s, app.vault.project_keys(s, project_id), entity_id), "entity_not_found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/suggestions/{suggestion_id}/reopen", status_code=status.HTTP_204_NO_CONTENT)
def reopen_suggestion(project_id: str, suggestion_id: str, s: Session = Depends(get_session)):
    _project(s, project_id)
    _run(lambda: undo.reopen_suggestion(s, project_id, suggestion_id), "entity_not_found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/issues/{issue_id}/reopen", status_code=status.HTTP_204_NO_CONTENT)
def reopen_issue(project_id: str, issue_id: str, s: Session = Depends(get_session)):
    _project(s, project_id)
    _run(lambda: issues.reopen_issue(s, project_id, issue_id), "issue_not_found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _run(fn, not_found: str) -> None:  # type: ignore[no-untyped-def]
    try:
        fn()
    except LookupError as exc:
        raise ApiError(not_found) from exc
    except ValueError as exc:  # UndoError or "nothing_to_undo"
        raise ApiError("nothing_to_undo") from exc
