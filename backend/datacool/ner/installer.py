"""Obtaining the model in the Mac application (ADR 0024).

Download: the only outgoing connection of Datacool, started by a click. It runs
in a ``spawn`` child that inherits no ``DATACOOL_*`` variable and knows only
the pinned URL, the expected size and the destination file. The child fetches
bytes and nothing else; the parent, which holds the master key and never
connects, checks size and SHA-256 and extracts (``archive.install``).

Import: the same archive sent by the interface, streamed to disk, then the
same checks. One operation per model at a time.
"""

import multiprocessing
import os
import threading
import urllib.parse
import urllib.request
from dataclasses import dataclass, replace
from pathlib import Path

from datacool.ner import archive
from datacool.ner.catalog import ARCHIVES, ArchiveSpec
from datacool.ner.download import is_installed
from datacool.ner.process import _without_datacool_environment

_spawn = multiprocessing.get_context("spawn")
CHUNK = 1024 * 1024
# The release URL redirects to GitHub's asset storage: only these hosts, only https.
ALLOWED_HOSTS = frozenset({"github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com"})


@dataclass(frozen=True)
class InstallState:
    # absent | downloading | importing | verifying | installed | failed
    state: str
    received: int = 0
    total: int = 0
    error: str | None = None


class _RedirectGuard(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class FetchRefused(RuntimeError):
    pass


def check_url(url: str) -> None:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS:
        raise FetchRefused("download_host_refused")


def fetch(conn, url: str, dest: str, size: int) -> None:  # type: ignore[no-untyped-def]
    """Child process. Sends ("progress", n) then ("done",) or ("error", code).
    Only codes cross the pipe, never an exception text."""
    os.umask(0o077)
    try:
        check_url(url)
        opener = urllib.request.build_opener(_RedirectGuard())
        received, last = 0, 0
        with opener.open(urllib.request.Request(url, headers={"User-Agent": "Datacool"}), timeout=60) as response, \
                open(dest, "wb") as out:
            check_url(response.geturl())
            while chunk := response.read(CHUNK):
                received += len(chunk)
                if received > size:
                    conn.send(("error", "archive_size_mismatch"))
                    return
                out.write(chunk)
                if received - last >= 8 * CHUNK:
                    conn.send(("progress", received))
                    last = received
        conn.send(("progress", received))
        conn.send(("done",))
    except FetchRefused:
        conn.send(("error", "download_host_refused"))
    except Exception:
        conn.send(("error", "download_failed"))


class Installer:
    """One per model name. Status is kept in memory: after a restart, the
    disk alone says whether the model is installed."""

    def __init__(self, models_dir: Path, name: str, spec: ArchiveSpec) -> None:
        self.models_dir, self.name, self.spec = models_dir, name, spec
        self.target = fetch  # replaced in tests
        self._lock = threading.Lock()
        self._state = InstallState("absent", total=spec.size)
        self._proc = None
        self._cancelled = False

    @property
    def incoming(self) -> Path:
        return self.models_dir / ".incoming" / f"{self.name}.tar"

    def status(self) -> InstallState:
        with self._lock:
            state = self._state
        if state.state in ("absent", "installed", "failed") and is_installed(self.models_dir, self.name):
            return InstallState("installed", self.spec.size, self.spec.size)
        return state

    def busy(self) -> bool:
        return self.status().state in ("downloading", "importing", "verifying")

    def _set(self, **changes) -> None:  # type: ignore[no-untyped-def]
        with self._lock:
            self._state = replace(self._state, **changes)

    def _prepare(self) -> None:
        self.incoming.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.incoming.unlink(missing_ok=True)
        self._cancelled = False

    def start_download(self) -> None:
        self._prepare()
        self._set(state="downloading", received=0, total=self.spec.size, error=None)
        threading.Thread(target=self._download, name="datacool-model-download", daemon=True).start()

    def _download(self) -> None:
        parent, child = _spawn.Pipe()
        proc = _spawn.Process(target=self.target, args=(child, self.spec.url, str(self.incoming), self.spec.size),
                              daemon=True, name="datacool-model-download")
        with _without_datacool_environment():
            proc.start()
        child.close()
        self._proc = proc
        outcome = "download_failed"
        try:
            while True:
                try:
                    message = parent.recv()
                except (EOFError, OSError):
                    break
                if message[0] == "progress":
                    self._set(received=int(message[1]))
                elif message[0] == "done":
                    outcome = None
                    break
                else:
                    outcome = str(message[1])
                    break
        finally:
            proc.join(5)
            if proc.is_alive():
                proc.terminate()
            self._proc = None
        if self._cancelled:
            self.incoming.unlink(missing_ok=True)
            self._set(state="absent", received=0, error=None)
        elif outcome:
            self.incoming.unlink(missing_ok=True)
            self._set(state="failed", error=outcome)
        else:
            self._install()

    def cancel(self) -> None:
        proc = self._proc
        if proc is not None and proc.is_alive():
            self._cancelled = True
            proc.terminate()

    def begin_import(self) -> Path:
        self._prepare()
        self._set(state="importing", received=0, total=self.spec.size, error=None)
        return self.incoming

    def import_progress(self, received: int) -> None:
        self._set(received=received)

    def import_failed(self, code: str) -> None:
        self.incoming.unlink(missing_ok=True)
        self._set(state="failed", error=code)

    def finish_import(self) -> None:
        threading.Thread(target=self._install, name="datacool-model-install", daemon=True).start()

    def _install(self) -> None:
        self._set(state="verifying")
        try:
            archive.install(self.models_dir, self.name, self.incoming, self.spec.size, self.spec.sha256)
        except archive.ArchiveRejected as exc:
            self._set(state="failed", error=exc.code)
        except OSError:
            self.incoming.unlink(missing_ok=True)
            self._set(state="failed", error="install_failed")
        else:
            self._set(state="installed", received=self.spec.size, error=None)


_installers: dict[tuple[str, str], Installer] = {}
_installers_lock = threading.Lock()


def get_installer(models_dir: Path, name: str) -> Installer | None:
    spec = ARCHIVES.get(name)
    if spec is None:
        return None
    key = (str(Path(models_dir).resolve()), name)
    with _installers_lock:
        if key not in _installers:
            _installers[key] = Installer(Path(models_dir), name, spec)
        return _installers[key]
