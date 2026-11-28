import ipaddress
import socket

import pytest
from fastapi.testclient import TestClient

from cloak.config import KeySource, Mode, Settings
from cloak.security import crypto

BASE_URL = "http://127.0.0.1:8765"


class OutboundBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def no_outbound_network(monkeypatch):
    """Every test runs with outbound connections blocked: Cloak must work offline."""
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
    )


@pytest.fixture
def client(settings):
    from cloak.main import create_app

    with TestClient(create_app(settings), base_url=BASE_URL) as c:
        yield c


@pytest.fixture
def project(client) -> dict:
    r = client.post("/api/projects", json={"name": "Cession site de Lyon", "description": "Due diligence Nova"})
    assert r.status_code == 201, r.text
    return r.json()
