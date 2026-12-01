"""Launcher logic, kept free of AppKit so it can be tested anywhere.

Single instance: before starting, the launcher asks the port who is there.
Datacool already running → open the browser and stop. Something else → say so
and stop. Only 127.0.0.1 is contacted (loopback, never the network).
"""

import http.client
import json
import logging
import logging.handlers
import os
import socket
import sys
import threading
import webbrowser
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

log = logging.getLogger("datacool.desktop")

LOG_DIR = Path.home() / "Library" / "Logs" / "Datacool"


class PortState(Enum):
    FREE = "free"
    DATACOOL = "datacool"
    OTHER = "other"


def probe(port: int, timeout: float = 1.0) -> PortState:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        # Plain IPv4 socket: no name resolution at all.
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        conn.sock = sock
        sock.connect(("127.0.0.1", port))
        conn.request("GET", "/api/v1/health", headers={"Host": f"127.0.0.1:{port}"})
        response = conn.getresponse()
        body = response.read(4096)
    except ConnectionRefusedError:
        return PortState.FREE
    except (OSError, http.client.HTTPException):
        return PortState.OTHER
    finally:
        conn.close()
    try:
        data = json.loads(body)
    except ValueError:
        return PortState.OTHER
    return PortState.DATACOOL if response.status == 200 and isinstance(data, dict) and data.get("status") == "ok" \
        and "ner" in data else PortState.OTHER


def bundle_root() -> Path | None:
    """Folder holding the bundled resources when frozen by PyInstaller."""
    root = getattr(sys, "_MEIPASS", None)
    return Path(root) if root else None


def configure_environment() -> None:
    """Defaults of the Mac application. An explicit environment variable wins
    (tests and diagnostics use a key file and another data folder)."""
    os.environ.setdefault("DATACOOL_MODE", "mac")
    os.environ.setdefault("DATACOOL_KEY_SOURCE", "keychain")
    root = bundle_root()
    if root is not None:
        os.environ.setdefault("DATACOOL_FRONTEND_DIR", str(root / "frontend"))


def configure_logging() -> Path:
    """Logs in ~/Library/Logs/Datacool, owner only, with the redacting
    formatter (exception messages masked, ADR 0018)."""
    from datacool.security.logs import install

    os.umask(0o077)
    LOG_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = LOG_DIR / "datacool.log"
    handler = logging.handlers.RotatingFileHandler(path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    root = logging.getLogger()
    root.handlers[:] = [handler]
    if sys.stderr is not None and sys.stderr.isatty():
        root.addHandler(logging.StreamHandler())
    install(os.environ.get("DATACOOL_LOG_EXCEPTION_DETAILS", "").lower() == "true")
    return path


@dataclass
class Server:
    """uvicorn in a background thread; the main thread runs the menu bar."""

    url: str
    _server: object
    _thread: threading.Thread

    @property
    def alive(self) -> bool:
        return self._thread.is_alive()

    @property
    def started(self) -> bool:
        return bool(getattr(self._server, "started", False))

    def stop(self, timeout: float = 30.0) -> None:
        # Triggers the FastAPI lifespan shutdown: job runner, then the NER child.
        self._server.should_exit = True  # type: ignore[attr-defined]
        self._thread.join(timeout)


def start_server() -> Server:
    """Builds the application in the calling thread (keychain, migrations:
    failures surface here) and serves it in a background thread."""
    import uvicorn

    from datacool.config import get_settings
    from datacool.main import create_app

    settings = get_settings()
    app = create_app(settings)
    config = uvicorn.Config(app, host=settings.host, port=settings.port, log_level="info",
                            access_log=False, log_config=None)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="datacool-server", daemon=True)
    thread.start()
    return Server(f"http://127.0.0.1:{settings.port}/", server, thread)


def open_interface(url: str) -> None:
    webbrowser.open(url)


def main() -> int:
    configure_environment()
    log_path = configure_logging()
    from datacool import __version__
    from datacool.config import get_settings

    port = get_settings().port
    state = probe(port)
    if state is PortState.DATACOOL:
        open_interface(f"http://127.0.0.1:{port}/")
        return 0

    from datacool.desktop import menubar

    if state is PortState.OTHER:
        menubar.alert("Datacool ne peut pas démarrer",
                      f"Le port {port} est déjà utilisé par une autre application.")
        return 1
    try:
        server = start_server()
    except Exception:
        log.exception("startup_failed")
        menubar.alert("Datacool n'a pas pu démarrer",
                      f"Le journal se trouve dans {log_path}. Il ne contient aucune donnée des documents.")
        return 1
    log.info("Datacool %s démarré", __version__)
    return menubar.run(server, __version__, log_path)
