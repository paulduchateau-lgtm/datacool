"""Service accounts: scopes per route, revocation, identity in the audit log."""

import hashlib

import pytest
from fastapi.testclient import TestClient
from helpers import wait_job

from datacool.accounts.scopes import PUBLIC, ROUTES, SCOPES
from datacool.config import Mode

V1 = "/api/v1"
ADMIN = "jeton-admin-de-test"


@pytest.fixture
def server(settings, monkeypatch):
    from datacool.main import create_app

    monkeypatch.setattr(settings, "mode", Mode.SERVER)
    monkeypatch.setattr(settings, "api_token_sha256", hashlib.sha256(ADMIN.encode()).hexdigest())
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8765", headers={"X-Datacool-Request": "1"}) as c:
        yield c


def _as(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _account(server, name: str, scopes: list[str]) -> str:
    r = server.post(f"{V1}/service-accounts", json={"name": name, "scopes": scopes}, headers=_as(ADMIN))
    assert r.status_code == 201, r.text
    return r.json()["token"]


def test_every_route_declares_its_scope(client):
    """A new route without an entry would silently be admin-only: make it explicit."""
    spec = client.get(f"{V1}/openapi.json").json()["paths"]
    routes = {(m.upper(), p) for p, ops in spec.items() for m in ops}
    assert routes - set(ROUTES) - PUBLIC == set()
    assert set(ROUTES.values()) <= set(SCOPES)


def test_scopes_are_enforced_per_route(server):
    pid = server.post(f"{V1}/projects", json={"name": "Dossier Kestrel"}, headers=_as(ADMIN)).json()["id"]
    docs = _account(server, "pipeline-docs", ["documents"])
    reader = _account(server, "lecteur", ["registry:read"])

    r = server.post(f"{V1}/projects/{pid}/documents", files={"file": ("a.txt", "Réunion avec Jean Dupont.".encode())},
                    headers=_as(docs))
    assert r.status_code == 201
    job = server.post(f"{V1}/projects/{pid}/process", headers=_as(docs)).json()["job_id"]
    assert wait_job(_Authed(server, docs), job)["status"] == "succeeded"

    forbidden = server.get(f"{V1}/projects/{pid}/entities", headers=_as(docs))
    assert forbidden.status_code == 403
    assert forbidden.json()["error"] == {**forbidden.json()["error"], "code": "forbidden_scope",
                                         "details": {"required": "registry:read"}}
    assert server.post(f"{V1}/projects", json={"name": "x"}, headers=_as(docs)).status_code == 403
    assert server.get(f"{V1}/projects/{pid}/entities", headers=_as(reader)).status_code == 200
    entity = server.get(f"{V1}/projects/{pid}/entities", headers=_as(reader)).json()[0]
    r = server.post(f"{V1}/projects/{pid}/entities/{entity['id']}/keep", json={"kept": True}, headers=_as(reader))
    assert r.status_code == 403
    assert server.get(f"{V1}/service-accounts", headers=_as(reader)).status_code == 403


def test_revoked_token_is_refused_and_tokens_are_not_stored(server, settings):
    token = _account(server, "temporaire", ["registry:read"])
    assert server.get(f"{V1}/projects", headers=_as(token)).status_code == 200
    account = next(a for a in server.get(f"{V1}/service-accounts", headers=_as(ADMIN)).json() if a["name"] == "temporaire")
    assert "token" not in account
    assert server.delete(f"{V1}/service-accounts/{account['id']}", headers=_as(ADMIN)).status_code == 204
    r = server.get(f"{V1}/projects", headers=_as(token))
    assert r.status_code == 401 and r.json()["error"]["code"] == "invalid_token"
    raw = b"".join(p.read_bytes() for p in settings.data_dir.rglob("*") if p.is_file())
    assert token.encode() not in raw


def test_account_names_and_scopes_are_validated(server):
    _account(server, "unique", ["restore"])
    r = server.post(f"{V1}/service-accounts", json={"name": "unique", "scopes": ["restore"]}, headers=_as(ADMIN))
    assert r.status_code == 409 and r.json()["error"]["code"] == "account_exists"
    r = server.post(f"{V1}/service-accounts", json={"name": "autre", "scopes": ["tout"]}, headers=_as(ADMIN))
    assert r.status_code == 422


def test_audit_log_records_the_acting_client_including_jobs(server):
    from datacool.audit.models import AuditEvent
    from datacool.db import session_factory

    token = _account(server, "mission-test", ["documents", "registry:read"])
    pid = server.post(f"{V1}/projects", json={"name": "x"}, headers=_as(ADMIN)).json()["id"]
    server.post(f"{V1}/projects/{pid}/documents", files={"file": ("a.txt", b"Note.")}, headers=_as(token))
    job = server.post(f"{V1}/projects/{pid}/process", headers=_as(token)).json()["job_id"]
    wait_job(_Authed(server, token), job)
    account_id = next(a["id"] for a in server.get(f"{V1}/service-accounts", headers=_as(ADMIN)).json()
                      if a["name"] == "mission-test")
    with session_factory()() as s:
        by_action = {e.action: e.user_id for e in s.query(AuditEvent).filter(AuditEvent.project_id == pid)}
    assert by_action["project.created"] == "bootstrap-admin"
    assert by_action["document.imported"] == account_id
    assert by_action["project.processed"] == account_id  # recorded inside the job thread


def test_mac_mode_actor_is_local(client, project):
    from datacool.audit.models import AuditEvent
    from datacool.db import session_factory

    with session_factory()() as s:
        event = s.query(AuditEvent).filter(AuditEvent.action == "project.created").first()
    assert event.user_id == "local"


class _Authed:
    """Adapter so helpers.wait_job can poll with a token."""

    def __init__(self, client, token):
        self.client, self.token = client, token

    def get(self, url):
        return self.client.get(url, headers=_as(self.token))


def test_transmit_only_account_cannot_restore_or_read_values(server):
    pid = server.post(f"{V1}/projects", json={"name": "x"}, headers=_as(ADMIN)).json()["id"]
    app_token = _account(server, "llm-gateway", ["transmit"])
    r = server.post(f"{V1}/projects/{pid}/transmissions", json={"text": "Note sur Jean Dupont."}, headers=_as(app_token))
    assert r.status_code == 201 and "Jean Dupont" not in r.text
    tid = r.json()["transmission_id"]
    r = server.post(f"{V1}/projects/{pid}/transmissions/{tid}/restore", json={"text": "x"}, headers=_as(app_token))
    assert r.status_code == 403 and r.json()["error"]["details"]["required"] == "restore"
    assert server.get(f"{V1}/projects/{pid}/entities", headers=_as(app_token)).status_code == 403


def test_account_limited_to_one_project_sees_nothing_else(server):
    from helpers import wait_job

    a = server.post(f"{V1}/projects", json={"name": "Projet A"}, headers=_as(ADMIN)).json()["id"]
    b = server.post(f"{V1}/projects", json={"name": "Projet B"}, headers=_as(ADMIN)).json()["id"]
    r = server.post(f"{V1}/service-accounts", headers=_as(ADMIN), json={
        "name": "limite-a", "scopes": ["documents", "registry:read", "audit:read"], "project_ids": [a]})
    token = r.json()["token"]
    assert [p["id"] for p in server.get(f"{V1}/projects", headers=_as(token)).json()] == [a]
    for path in (f"/projects/{b}", f"/projects/{b}/entities", f"/projects/{b}/documents"):
        r = server.get(V1 + path, headers=_as(token))
        assert r.status_code == 404 and r.json()["error"]["code"] == "project_not_found"
    server.post(f"{V1}/projects/{b}/documents", files={"file": ("x.txt", b"Note.")}, headers=_as(ADMIN))
    job_b = server.post(f"{V1}/projects/{b}/process", headers=_as(ADMIN)).json()["job_id"]
    wait_job(_Authed(server, ADMIN), job_b)
    assert server.get(f"{V1}/jobs/{job_b}", headers=_as(token)).json()["error"]["code"] == "job_not_found"
    events = server.get(f"{V1}/audit/events", headers=_as(token)).json()["events"]
    assert events and {e["project_id"] for e in events} == {a}
    r = server.post(f"{V1}/service-accounts", headers=_as(ADMIN),
                    json={"name": "admin-limite", "scopes": ["admin"], "project_ids": [a]})
    assert r.status_code == 422  # a restricted account cannot administer
