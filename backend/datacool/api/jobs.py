import asyncio
import json
from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from datacool.api.errors import ApiError
from datacool.api.deps import require_auth
from datacool.audit import service as audit
from datacool.db import get_session, session_factory
from datacool.jobs.models import TERMINAL, Job

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_auth)])


class JobOut(BaseModel):
    id: str
    project_id: str | None
    kind: str
    status: str
    progress: float
    current_step: str | None
    completed_steps: list[str]
    error_code: str | None
    created_at: datetime
    finished_at: datetime | None


class JobIn(BaseModel):
    kind: str
    project_id: str | None = None


def _runner(request: Request):
    return request.app.state.runner


@router.post("/jobs", response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
def submit(body: JobIn, request: Request, s: Session = Depends(get_session)):
    try:
        job_id = _runner(request).submit(body.kind, project_id=body.project_id,
                                         payload={"project_id": body.project_id})
    except ValueError as exc:
        raise ApiError("unknown_job_kind") from exc
    return s.get(Job, job_id)


@router.get("/jobs/{job_id}", response_model=JobOut)
def show(job_id: str, request: Request, s: Session = Depends(get_session)):
    job = _visible(s, request, job_id)
    if job is None:
        raise ApiError("job_not_found")
    return job


@router.post("/jobs/{job_id}/cancel", status_code=status.HTTP_202_ACCEPTED)
def cancel(job_id: str, request: Request, s: Session = Depends(get_session)):
    _visible(s, request, job_id)
    _runner(request).cancel(job_id)
    return {"ok": True}


@router.post("/jobs/{job_id}/resume", status_code=status.HTTP_202_ACCEPTED)
def resume(job_id: str, request: Request, s: Session = Depends(get_session)):
    _visible(s, request, job_id)
    try:
        _runner(request).resume(job_id)
    except ValueError as exc:
        raise ApiError("job_not_resumable") from exc
    return {"ok": True}


@router.get("/jobs/{job_id}/events")
async def events(job_id: str, request: Request):
    """Server-Sent Events: one message per progress change, until the job ends."""

    with session_factory()() as s:
        _visible(s, request, job_id)

    async def stream():
        last = None
        while True:
            with session_factory()() as s:
                job = s.get(Job, job_id)
                if job is None:
                    yield "event: error\ndata: {\"error\":\"not_found\"}\n\n"
                    return
                state = JobOut.model_validate(job, from_attributes=True).model_dump(mode="json")
            if state != last:
                yield f"data: {json.dumps(state)}\n\n"
                last = state
            if state["status"] in TERMINAL:
                return
            await asyncio.sleep(0.25)

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.get("/audit/verify")
def verify(s: Session = Depends(get_session)):
    intact, count = audit.verify_chain(s)
    return {"intact": intact, "events": count}


def _visible(s: Session, request: Request, job_id: str) -> Job:
    """A job of a project the account cannot see answers "not found"."""
    job = s.get(Job, job_id)
    if job is None or not request.state.actor.sees(job.project_id):
        raise ApiError("job_not_found")
    return job
