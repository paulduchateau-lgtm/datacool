import socket

import pytest
from fastapi.testclient import TestClient

from datacool.audit import service as audit
from datacool.audit.models import AuditEvent
from datacool.config import KeySource, Mode, Settings
from datacool.db import session_factory
from datacool.security import crypto
from tests.conftest import OutboundBlocked


def test_audit_refuses_free_text(client):
    with session_factory()() as s:
        with pytest.raises(audit.UnsafeAuditMetadata):
            audit.record(s, "document.imported", filename="Protocole Jean Dupont.pdf")
        audit.record(s, "document.imported", pages=4, status="imported")


def test_audit_never_contains_filenames(client, project):
    client.post(f"/api/v1/projects/{project['id']}/documents",
                files={"file": ("Dupont_licenciement.pdf", b"%PDF-1.4 x")})
    with session_factory()() as s:
        dump = repr([(e.action, e.sanitized_metadata) for e in s.query(AuditEvent)])
    assert "Dupont" not in dump and "licenciement" not in dump


def test_audit_chain_detects_tampering(client, project):
    assert client.get("/api/v1/audit/verify").json()["intact"] is True
    with session_factory()() as s:
        first = s.query(AuditEvent).order_by(AuditEvent.seq).first()
        first.action = "project.renamed"
        s.commit()
    assert client.get("/api/v1/audit/verify").json()["intact"] is False


def test_data_files_are_owner_only(client, project, settings):
    client.post(f"/api/v1/projects/{project['id']}/documents", files={"file": ("a.pdf", b"%PDF-1.4 x")})
    for path in settings.data_dir.rglob("*"):
        assert path.stat().st_mode & 0o077 == 0, path


def test_dns_rebinding_host_is_refused(client):
    r = client.get("/api/v1/health", headers={"host": "evil.example"})
    assert r.status_code == 400


def test_security_headers(client):
    r = client.get("/api/v1/health")
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["cache-control"] == "no-store"


def test_mac_mode_refuses_public_bind(tmp_path):
    with pytest.raises(ValueError):
        Settings(mode=Mode.MAC, host="0.0.0.0", data_dir=tmp_path)


def test_server_mode_requires_token(tmp_path):
    import hashlib

    token = "jeton-de-test"
    settings = Settings(mode=Mode.SERVER, host="0.0.0.0", data_dir=tmp_path, key_source=KeySource.ENV,
                        allow_env_key=True, master_key_hex=crypto.new_key().hex(),
                        api_token_sha256=hashlib.sha256(token.encode()).hexdigest())
    from datacool.main import create_app

    with TestClient(create_app(settings)) as c:
        assert c.get("/api/v1/projects").status_code == 401
        assert c.get("/api/v1/projects", headers={"Authorization": "Bearer faux"}).status_code == 401
        assert c.get("/api/v1/projects", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_fastapi_telemetry_disabled_even_if_env_requests_it(settings, monkeypatch):
    monkeypatch.setenv("FASTAPI_OTEL_AUTO_CONFIGURE", "true")
    from datacool.main import create_app

    app = create_app(settings)
    assert app._native_telemetry.enabled() is False
    assert app._telemetry["auto_configure"] is False


def test_outbound_network_is_blocked_during_tests():
    with pytest.raises(OutboundBlocked):
        socket.create_connection(("93.184.216.34", 443), timeout=1)
