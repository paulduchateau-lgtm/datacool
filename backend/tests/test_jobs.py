import json
import threading
import time

from datacool.db import session_factory
from datacool.jobs.models import Job, JobStatus
from datacool.jobs.runner import JobContext, register

PDF = b"%PDF-1.4 test"


def _wait(client, job_id, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        job = client.get(f"/api/v1/jobs/{job_id}").json()
        if job["status"] in {"succeeded", "failed", "cancelled"}:
            return job
        time.sleep(0.05)
    raise AssertionError("La tâche n'a pas terminé")


def test_vault_verify_succeeds_and_streams_progress(client, project):
    client.post(f"/api/v1/projects/{project['id']}/documents", files={"file": ("a.pdf", PDF)})
    job = client.post("/api/v1/jobs", json={"kind": "vault.verify", "project_id": project["id"]}).json()
    with client.stream("GET", f"/api/v1/jobs/{job['id']}/events") as r:
        events = [json.loads(line[5:]) for line in r.iter_lines() if line.startswith("data:")]
    assert events[-1]["status"] == "succeeded"
    assert events[-1]["completed_steps"] == ["audit_chain", "blobs"]


def test_vault_verify_detects_tampered_file(client, project, settings):
    client.post(f"/api/v1/projects/{project['id']}/documents", files={"file": ("a.pdf", PDF)})
    blob = next((settings.blob_dir / project["id"]).iterdir())
    data = bytearray(blob.read_bytes())
    data[-1] ^= 1
    blob.write_bytes(bytes(data))
    job = client.post("/api/v1/jobs", json={"kind": "vault.verify", "project_id": project["id"]}).json()
    done = _wait(client, job["id"])
    assert done["status"] == "failed" and done["error_code"] == "blob_integrity_failed"


def test_unknown_job_kind(client):
    assert client.post("/api/v1/jobs", json={"kind": "nope"}).status_code == 422


gate = threading.Event()
calls: list[str] = []


def _slow(ctx: JobContext) -> None:
    calls.append("slow")
    while not gate.is_set():
        ctx.check_cancelled()
        time.sleep(0.02)


def _after(ctx: JobContext) -> None:
    calls.append("after")


register("test.slow", [("slow", _slow), ("after", _after)])


def _leaky(ctx: JobContext) -> None:
    raise RuntimeError("Échec en lisant le contrat de Jean Dupont")


register("test.leaky", [("leaky", _leaky)])


def test_job_errors_never_store_exception_text(client):
    job = client.post("/api/v1/jobs", json={"kind": "test.leaky"}).json()
    done = _wait(client, job["id"])
    assert done["status"] == "failed" and done["error_code"] == "internal_error"
    with session_factory()() as s:
        row = s.get(Job, job["id"])
        assert "Dupont" not in repr(vars(row))


def test_cancel_running_job(client):
    gate.clear()
    job = client.post("/api/v1/jobs", json={"kind": "test.slow"}).json()
    time.sleep(0.2)
    client.post(f"/api/v1/jobs/{job['id']}/cancel")
    assert _wait(client, job["id"])["status"] == "cancelled"


def test_interrupted_job_resumes_from_unfinished_step(client):
    calls.clear()
    with session_factory()() as s:
        # Simulates a process stopped after the first step completed.
        job = Job(kind="test.slow", status=JobStatus.INTERRUPTED, completed_steps=["slow"], payload={})
        s.add(job)
        s.commit()
        job_id = job.id
    assert client.post(f"/api/v1/jobs/{job_id}/resume").status_code == 202
    done = _wait(client, job_id)
    assert done["status"] == "succeeded"
    assert calls == ["after"]  # the completed step was not re-run


def test_recover_marks_running_jobs_interrupted(client):
    with session_factory()() as s:
        job = Job(kind="test.slow", status=JobStatus.RUNNING, payload={})
        s.add(job)
        s.commit()
        job_id = job.id
    assert client.app.state.runner.recover() == 1
    assert client.get(f"/api/v1/jobs/{job_id}").json()["status"] == "interrupted"
