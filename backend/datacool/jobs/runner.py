"""Persistent job runner.

Jobs are rows in the database and run in a small thread pool. A job is a list
of named steps; completed steps are recorded, so an interrupted job (process
stopped mid-run) resumes from the first unfinished step. Steps must therefore
be idempotent. Cancellation is cooperative: checked between steps and through
``JobContext.check_cancelled()`` inside long steps.
"""

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC

from sqlalchemy import select, update

from datacool.accounts.actor import Actor
from datacool.accounts.actor import current as current_actor
from datacool.context import AppContext
from datacool.db import session_factory, utcnow
from datacool.jobs.models import TERMINAL, Job, JobStatus

log = logging.getLogger("datacool.jobs")


class JobCancelled(Exception):
    pass


class JobError(Exception):
    """Raise with a stable, non-sensitive code; it is stored on the job."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass
class JobContext:
    app: AppContext
    job_id: str
    payload: dict
    _base: float
    _span: float

    def report(self, fraction: float) -> None:
        """Progress within the current step, 0..1."""
        with session_factory()() as s:
            s.execute(update(Job).where(Job.id == self.job_id)
                      .values(progress=round(self._base + self._span * min(max(fraction, 0), 1), 4)))
            s.commit()

    def check_cancelled(self) -> None:
        """Called between units of work: cancellation and the duration limit."""
        with session_factory()() as s:
            job = s.get(Job, self.job_id)
            if job.cancel_requested:
                raise JobCancelled()
            started = job.started_at.replace(tzinfo=UTC) if job.started_at.tzinfo is None else job.started_at
            if (utcnow() - started).total_seconds() > self.app.settings.max_job_seconds:
                raise JobError("time_limit_exceeded")


Step = tuple[str, Callable[[JobContext], None]]
_REGISTRY: dict[str, list[Step]] = {}
_AROUND: dict[str, Callable[[], AbstractContextManager]] = {}


def register(kind: str, steps: list[Step], around: Callable[[], AbstractContextManager] | None = None) -> None:
    """``around``: a context held for the whole job (e.g. keeps the NER process loaded)."""
    _REGISTRY[kind] = steps
    if around is not None:
        _AROUND[kind] = around


class JobRunner:
    def __init__(self, app: AppContext, workers: int) -> None:
        self.app = app
        self.pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="datacool-job")

    def recover(self) -> int:
        """Called at startup: jobs left running by a stopped process are marked interrupted."""
        with session_factory()() as s:
            res = s.execute(update(Job).where(Job.status == JobStatus.RUNNING).values(status=JobStatus.INTERRUPTED))
            s.commit()
            return res.rowcount or 0

    def submit(self, kind: str, *, project_id: str | None, payload: dict) -> str:
        if kind not in _REGISTRY:
            raise ValueError(f"Type de tâche inconnu : {kind}")
        actor = current_actor.get()
        if actor is not None:  # who started the job, for the audit events it records
            payload = {**payload, "_actor": {"id": actor.id, "name": actor.name}}
        with session_factory()() as s:
            job = Job(kind=kind, project_id=project_id, payload=payload)
            s.add(job)
            s.commit()
            job_id = job.id
        self.pool.submit(self._run, job_id)
        return job_id

    def resume(self, job_id: str) -> None:
        with session_factory()() as s:
            job = s.get(Job, job_id)
            if job is None or job.status not in {JobStatus.INTERRUPTED, JobStatus.FAILED}:
                raise ValueError("Seule une tâche interrompue ou échouée peut reprendre.")
            job.status, job.error_code, job.cancel_requested = JobStatus.QUEUED, None, False
            s.commit()
        self.pool.submit(self._run, job_id)

    def cancel(self, job_id: str) -> None:
        with session_factory()() as s:
            s.execute(update(Job).where(Job.id == job_id).values(cancel_requested=True))
            s.execute(update(Job).where(Job.id == job_id, Job.status == JobStatus.QUEUED)
                      .values(status=JobStatus.CANCELLED, finished_at=utcnow()))
            s.commit()

    def shutdown(self) -> None:
        self.pool.shutdown(wait=True, cancel_futures=True)

    def _run(self, job_id: str) -> None:
        with session_factory()() as s:
            job = s.get(Job, job_id)
            if job is None or job.status in TERMINAL:
                return
            job.status, job.started_at = JobStatus.RUNNING, job.started_at or utcnow()
            s.commit()
            kind, payload, done = job.kind, dict(job.payload), list(job.completed_steps)
        steps = _REGISTRY[kind]
        who = payload.get("_actor")
        current_actor.set(Actor(who["id"], who["name"], frozenset()) if who else None)
        try:
            with _AROUND.get(kind, nullcontext)():
                self._steps(job_id, steps, payload, done)
            self._set(job_id, status=JobStatus.SUCCEEDED, current_step=None, progress=1.0, finished_at=utcnow())
        except JobCancelled:
            self._set(job_id, status=JobStatus.CANCELLED, finished_at=utcnow())
        except JobError as exc:
            self._set(job_id, status=JobStatus.FAILED, error_code=exc.code, finished_at=utcnow())
        except Exception:  # never store the exception text: it may quote document content
            log.exception("Tâche %s en échec", job_id)
            self._set(job_id, status=JobStatus.FAILED, error_code="internal_error", finished_at=utcnow())

    def _steps(self, job_id: str, steps: list[Step], payload: dict, done: list[str]) -> None:
        for index, (name, fn) in enumerate(steps):
            if name in done:
                continue
            self._set(job_id, current_step=name, progress=index / len(steps))
            ctx = JobContext(self.app, job_id, payload, index / len(steps), 1 / len(steps))
            ctx.check_cancelled()
            fn(ctx)
            done.append(name)
            self._set(job_id, completed_steps=list(done), progress=(index + 1) / len(steps))

    @staticmethod
    def _set(job_id: str, **values: object) -> None:
        with session_factory()() as s:
            s.execute(update(Job).where(Job.id == job_id).values(**values))
            s.commit()
