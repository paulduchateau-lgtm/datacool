import ipaddress
import socket

import pytest
from fastapi.testclient import TestClient

from datacool.config import KeySource, Mode, Settings
from datacool.security import crypto

BASE_URL = "http://127.0.0.1:8765"


class OutboundBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def no_outbound_network(monkeypatch):
    """Every test runs with outbound connections blocked: Datacool must work offline."""
    real_connect = socket.socket.connect

    def guarded(self, address):  # type: ignore[no-untyped-def]
        host = address[0] if isinstance(address, tuple) else address
        try:
            if isinstance(host, str) and ipaddress.ip_address(host).is_loopback:
                return real_connect(self, address)
        except ValueError:
            pass
        if self.family == socket.AF_UNIX:
            return real_connect(self, address)
        raise OutboundBlocked(f"Connexion sortante interdite : {address!r}")

    monkeypatch.setattr(socket.socket, "connect", guarded)
    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda *a, **k: (_ for _ in ()).throw(OutboundBlocked("Résolution DNS interdite")))


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        mode=Mode.MAC,
        data_dir=tmp_path / "data",
        key_source=KeySource.ENV,
        allow_env_key=True,
        master_key_hex=crypto.new_key().hex(),
        job_workers=1,
        export_root=tmp_path / "exports",
    )


@pytest.fixture
def client(settings):
    from datacool.main import create_app

    with TestClient(create_app(settings), base_url=BASE_URL, headers={"X-Datacool-Request": "1"}) as c:
        yield c


@pytest.fixture
def project(client) -> dict:
    r = client.post("/api/v1/projects", json={"name": "Cession site de Lyon", "description": "Due diligence Nova"})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def other_project(client) -> str:
    r = client.post("/api/v1/projects", json={"name": "Autre dossier"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


@pytest.fixture(autouse=True)
def no_ocr_by_default(monkeypatch):
    """OCR is slow to start (Apple Vision loads its model): tests that need it
    opt in with the ``ocr`` fixture."""
    from datacool.ocr import engine

    monkeypatch.setenv("DATACOOL_OCR_ENGINE", "none")
    engine.get_engine.cache_clear()
    yield
    engine.get_engine.cache_clear()


class StubNer:
    """Test double for the NER engine: detects nothing. Tests about other
    features use it so they do not need the 1 GB model; NER itself is
    covered by tests/test_ner.py with the real model."""

    name = "ner.stub"

    def analyze(self, text, language):  # type: ignore[no-untyped-def]
        return []

    def analyze_batch(self, texts, language):  # type: ignore[no-untyped-def]
        return [[] for _ in texts]


@pytest.fixture(autouse=True)
def stub_ner(request, monkeypatch):
    if "real_ner" in request.keywords or "ner_process" in request.keywords:
        return
    from datacool.ner import service

    monkeypatch.setattr(service, "recognizer_for", lambda settings, ner: StubNer())
