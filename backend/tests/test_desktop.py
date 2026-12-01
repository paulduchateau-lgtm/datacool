"""Mac application launcher (ADR 0023): single instance check and defaults.
The AppKit menu bar itself is not exercised here (checked by hand on the built app)."""

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from datacool.desktop import app as desktop


def _serve(body: bytes, status: int = 200):  # type: ignore[no-untyped-def]
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            self.send_response(status)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args) -> None:  # type: ignore[no-untyped-def]
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_free_port() -> None:
    assert desktop.probe(_free_port()) is desktop.PortState.FREE


def test_datacool_already_running() -> None:
    body = json.dumps({"status": "ok", "version": "0.1.0", "mode": "mac", "ner": {}}).encode()
    server = _serve(body)
    try:
        assert desktop.probe(server.server_port) is desktop.PortState.DATACOOL
    finally:
        server.shutdown()


@pytest.mark.parametrize("body,status", [(b"<html>autre</html>", 200), (b'{"status": "ok"}', 200),
                                         (json.dumps({"status": "ok", "ner": {}}).encode(), 500)])
def test_port_taken_by_something_else(body: bytes, status: int) -> None:
    server = _serve(body, status)
    try:
        assert desktop.probe(server.server_port) is desktop.PortState.OTHER
    finally:
        server.shutdown()


def test_environment_defaults_do_not_override(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("DATACOOL_KEY_SOURCE", "file")
    monkeypatch.delenv("DATACOOL_MODE", raising=False)
    monkeypatch.delenv("DATACOOL_FRONTEND_DIR", raising=False)
    monkeypatch.setattr(desktop.sys, "_MEIPASS", str(tmp_path), raising=False)
    desktop.configure_environment()
    assert desktop.os.environ["DATACOOL_KEY_SOURCE"] == "file"
    assert desktop.os.environ["DATACOOL_MODE"] == "mac"
    assert desktop.os.environ["DATACOOL_FRONTEND_DIR"] == str(tmp_path / "frontend")
