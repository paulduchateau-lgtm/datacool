"""Contract of API v1: paths, error envelope, idempotency, OpenAPI snapshot."""

import uuid

from helpers import export, process, upload

from datacool.api.errors import CODES
from datacool.contract import CONTRACT, current_openapi, render

V1 = "/api/v1"


def _error(r, status: int, code: str) -> dict:
    assert r.status_code == status, r.text
    body = r.json()
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code and body["error"]["code"] in CODES
    return body["error"]


def test_openapi_matches_committed_contract():
    """If this fails: the API changed. Review, then run `uv run datacool api openapi`."""
    assert render(current_openapi()) == CONTRACT.read_text()


def test_every_route_is_versioned(client):
    paths = client.get(f"{V1}/openapi.json").json()["paths"]
    assert paths and all(p.startswith(f"{V1}/") for p in paths)
    assert client.get("/api/projects").status_code == 404  # no unversioned alias


def test_error_envelope_and_stable_codes(client, project):
    _error(client.get(f"{V1}/projects/{'0' * 32}"), 404, "project_not_found")
    _error(client.get(f"{V1}/nothing-here"), 404, "not_found")
    _error(client.post(f"{V1}/projects", json={"name": "x", "policy": "inconnue"}), 422, "unknown_policy")
    _error(client.post(f"{V1}/jobs", json={"kind": "nope"}), 422, "unknown_job_kind")
    _error(client.post(f"{V1}/projects/{project['id']}/issues/{'0' * 32}/resolve", json={"action": "exclude_document"}),
           404, "issue_not_found")
    _error(client.post(f"{V1}/projects", json={"name": "x"}, headers={"X-Datacool-Request": "0"}), 403, "origin_refused")


def test_validation_errors_never_echo_submitted_values(client, project):
    secret = "Jean Dupont FR7630006000011234567890189"
    r = client.post(f"{V1}/projects/{project['id']}/restore", json={"text": secret, "export_id": "pas-un-id"})
    err = _error(r, 422, "validation_error")
    assert secret not in r.text and "FR763000" not in r.text
    assert err["details"]["fields"][0]["loc"][-1] == "export_id"


def test_server_mode_errors_use_the_envelope(settings, monkeypatch):
    import hashlib

    from fastapi.testclient import TestClient

    from datacool.config import Mode
    from datacool.main import create_app

    monkeypatch.setattr(settings, "mode", Mode.SERVER)
    monkeypatch.setattr(settings, "api_token_sha256", hashlib.sha256(b"ok").hexdigest())
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
        _error(c.get(f"{V1}/projects"), 401, "unauthorized")
        _error(c.get(f"{V1}/projects", headers={"Authorization": "Bearer non"}), 401, "invalid_token")


def test_idempotent_create_is_replayed_not_duplicated(client):
    key = {"Idempotency-Key": str(uuid.uuid4())}
    first = client.post(f"{V1}/projects", json={"name": "Dossier Arcole"}, headers=key)
    again = client.post(f"{V1}/projects", json={"name": "Dossier Arcole"}, headers=key)
    assert first.status_code == again.status_code == 201
    assert again.json()["id"] == first.json()["id"] and again.headers["idempotent-replayed"] == "true"
    assert sum(p["name"] == "Dossier Arcole" for p in client.get(f"{V1}/projects").json()) == 1
    _error(client.post(f"{V1}/projects", json={"name": "Autre"}, headers=key), 422, "idempotency_conflict")
    _error(client.post(f"{V1}/projects", json={"name": "x"}, headers={"Idempotency-Key": "court"}),
           422, "invalid_idempotency_key")


def test_idempotent_upload_and_export(client, project):
    pid, key = project["id"], {"Idempotency-Key": "upload-" + uuid.uuid4().hex}
    a = client.post(f"{V1}/projects/{pid}/documents", files={"file": ("a.txt", b"Note de Claire Moreau.")}, headers=key)
    b = client.post(f"{V1}/projects/{pid}/documents", files={"file": ("a.txt", b"Note de Claire Moreau.")}, headers=key)
    assert a.json()["id"] == b.json()["id"] and len(client.get(f"{V1}/projects/{pid}/documents").json()) == 1
    process(client, pid)
    key = {"Idempotency-Key": "export-" + uuid.uuid4().hex}
    e1 = client.post(f"{V1}/projects/{pid}/exports", json={"format": "md"}, headers=key).json()
    e2 = client.post(f"{V1}/projects/{pid}/exports", json={"format": "md"}, headers=key).json()
    assert e1["id"] == e2["id"] and len(client.get(f"{V1}/projects/{pid}/exports").json()) == 1


def test_stored_responses_are_encrypted_and_restore_is_not_stored(client, project, settings):
    pid = project["id"]
    client.post(f"{V1}/projects", json={"name": "Projet Kestrel confidentiel"},
                headers={"Idempotency-Key": uuid.uuid4().hex})
    upload(client, pid, "a.txt", "Réunion avec Jean Dupont.".encode())
    process(client, pid)
    exp = export(client, pid)
    token = client.get(f"{V1}/projects/{pid}/entities").json()[0]["pseudonym"]
    key = {"Idempotency-Key": uuid.uuid4().hex}
    r = client.post(f"{V1}/projects/{pid}/restore", json={"text": f"Voir {token}", "export_id": exp["id"]}, headers=key)
    assert "Jean Dupont" in r.text and "idempotent-replayed" not in r.headers
    from datacool.db import session_factory
    from datacool.idempotency.models import IdempotencyRecord

    with session_factory()() as s:
        assert s.query(IdempotencyRecord).count() == 1  # the project creation only
    raw = b"".join(p.read_bytes() for p in settings.data_dir.rglob("*") if p.is_file())
    assert b"Kestrel" not in raw and b"Jean Dupont" not in raw
