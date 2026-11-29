"""Activity log through the API (portée ``audit:read``). Events only carry
ids, counts and codes (allow-list enforced at write time), never values.
Each event comes with its chain hashes, so a client can check a segment."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.api.deps import require_auth
from datacool.api.projects import _project
from datacool.audit.models import AuditEvent
from datacool.db import get_session

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_auth)])


class EventOut(BaseModel):
    seq: int
    timestamp: datetime
    project_id: str | None
    action: str
    object_type: str | None
    object_id: str | None
    actor: str | None
    metadata: dict
    prev_hash: str
    hash: str


class EventPage(BaseModel):
    events: list[EventOut]
    next_after_seq: int | None


def _page(s: Session, project_id: str | None, action_prefix: str | None, actor: str | None,
          after_seq: int, limit: int, visible: frozenset[str] | None = None) -> EventPage:
    query = select(AuditEvent).where(AuditEvent.seq > after_seq).order_by(AuditEvent.seq).limit(limit + 1)
    if visible is not None:  # a restricted account only reads its projects' events
        query = query.where(AuditEvent.project_id.in_(visible))
    if project_id:
        query = query.where(AuditEvent.project_id == project_id)
    if action_prefix:
        query = query.where(AuditEvent.action.startswith(action_prefix))
    if actor:
        query = query.where(AuditEvent.user_id == actor)
    rows = list(s.scalars(query))
    events = [EventOut(seq=e.seq, timestamp=e.timestamp, project_id=e.project_id, action=e.action,
                       object_type=e.object_type, object_id=e.object_id, actor=e.user_id,
                       metadata=e.sanitized_metadata, prev_hash=e.prev_hash, hash=e.hash) for e in rows[:limit]]
    return EventPage(events=events, next_after_seq=events[-1].seq if len(rows) > limit else None)


_FILTERS = {"action_prefix": Query(default=None, pattern=r"^[a-z0-9_.]{1,48}$"),
            "actor": Query(default=None, pattern=r"^[a-z0-9-]{1,64}$")}


@router.get("/audit/events", response_model=EventPage)
def events(project_id: str | None = Query(default=None, pattern=r"^[0-9a-f]{32}$"),
           action_prefix: str | None = _FILTERS["action_prefix"], actor: str | None = _FILTERS["actor"],
           after_seq: int = Query(default=0, ge=0), limit: int = Query(default=100, ge=1, le=500),
           request: Request = None, s: Session = Depends(get_session)):  # type: ignore[assignment]
    return _page(s, project_id, action_prefix, actor, after_seq, limit, request.state.actor.projects)


@router.get("/projects/{project_id}/audit/events", response_model=EventPage)
def project_events(project_id: str, action_prefix: str | None = _FILTERS["action_prefix"],
                   actor: str | None = _FILTERS["actor"], after_seq: int = Query(default=0, ge=0),
                   limit: int = Query(default=100, ge=1, le=500), s: Session = Depends(get_session)):
    _project(s, project_id)
    return _page(s, project_id, action_prefix, actor, after_seq, limit)
