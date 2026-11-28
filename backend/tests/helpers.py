import io
import time
import zipfile


def wait_job(client, job_id: str, timeout: float = 120.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/api/v1/jobs/{job_id}").json()
        if job["status"] in ("succeeded", "failed", "cancelled", "interrupted"):
            return job
        time.sleep(0.05)
    raise TimeoutError(job_id)


def upload(client, project_id: str, name: str, data: bytes) -> dict:
    r = client.post(f"/api/v1/projects/{project_id}/documents", files={"file": (name, data)})
    assert r.status_code == 201, r.text
    return r.json()


def process(client, project_id: str) -> dict:
    r = client.post(f"/api/v1/projects/{project_id}/process")
    assert r.status_code == 202, r.text
    job = wait_job(client, r.json()["job_id"])
    assert job["status"] == "succeeded", job
    return client.get(f"/api/v1/projects/{project_id}/summary").json()


def export(client, project_id: str, **body) -> dict:
    r = client.post(f"/api/v1/projects/{project_id}/exports", json={"format": "md", **body})
    assert r.status_code == 201, r.text
    return r.json()


def export_files(client, project_id: str, export_id: str) -> dict[str, str]:
    r = client.get(f"/api/v1/projects/{project_id}/exports/{export_id}/download")
    assert r.status_code == 200, r.text
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        return {n: zf.read(n).decode() for n in zf.namelist()}
