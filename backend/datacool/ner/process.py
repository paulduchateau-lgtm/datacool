"""Parent-side handle on the GLiNER child process (ADR 0019).

One child per model at most: a request arriving during a load waits on the
engine's lock, it does not fail. Failures raise ``NerUnavailable`` with a
stable code, never an exception text.
"""

import multiprocessing
import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from datacool.ner import worker

LOAD_TIMEOUT = 600.0
_spawn = multiprocessing.get_context("spawn")  # fresh interpreter: inherits no key, no vault state


class NerUnavailable(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        # model_not_installed | ner_dependencies_missing | model_load_failed | ner_disabled
        # | ner_worker_crashed | ner_inference_failed
        self.code = code


_errors: dict[tuple[str, str], str] = {}
_environ_lock = threading.Lock()


@contextmanager
def _without_datacool_environment():  # type: ignore[no-untyped-def]
    """A spawned child inherits the environment: hide every DATACOOL_* variable
    (master key, key file path, tokens) while it starts. It needs none; the
    settings were read at startup, so the parent does not miss them meanwhile."""
    with _environ_lock:
        hidden = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith("DATACOOL_")}
        try:
            yield
        finally:
            os.environ.update(hidden)  # last load failure per model, for status
_activity = 0  # running document jobs: no unload while > 0
_activity_lock = threading.Lock()


@contextmanager
def activity():  # type: ignore[no-untyped-def]
    """Held by a document processing job for its whole duration."""
    global _activity
    with _activity_lock:
        _activity += 1
    try:
        yield
    finally:
        with _activity_lock:
            _activity -= 1


class Engine:
    """Parent-side handle on one model's child process. ``inference`` has the
    signature of ``GLiNER.inference``, so the recognizer does not know where
    the model runs."""

    def __init__(self, key: tuple[str, str], folder: Path, onnx_file: str | None) -> None:
        self.key, self.folder, self.onnx_file = key, folder, onnx_file
        self.idle_seconds = 0
        self.target = worker.serve  # a fake in tests (tests/fake_ner_worker.py)
        self.load_seconds: float | None = None
        self.starts = 0
        self.last_used = time.monotonic()
        self._lock = threading.Lock()  # one load, one inference at a time
        self._holders = 0
        self._proc = None
        self._conn = None

    @property
    def loaded(self) -> bool:
        return self._proc is not None and self._proc.is_alive()

    @property
    def pid(self) -> int | None:
        return self._proc.pid if self.loaded else None

    @contextmanager
    def hold(self):  # type: ignore[no-untyped-def]
        with _activity_lock:
            self._holders += 1
        try:
            yield
        finally:
            with _activity_lock:
                self._holders -= 1
                self.last_used = time.monotonic()

    def ensure_started(self) -> None:
        with self.hold(), self._lock:
            self._start()

    def inference(self, texts: list[str], labels: list[str], *, threshold: float, flat_ner: bool = True,
                  batch_size: int = 8) -> list[list[dict]]:
        with self.hold(), self._lock:
            self._start()
            try:
                self._conn.send(("infer", texts, list(labels), threshold))
            except (OSError, ValueError):
                self._stop(crashed=True)
                raise NerUnavailable("ner_worker_crashed") from None
            kind, value = self._receive(timeout=None, on_death="ner_worker_crashed")
            if kind != "ok":
                raise NerUnavailable(value)
            return value

    def _start(self) -> None:
        if self.loaded:
            return
        self._stop()
        parent, child = _spawn.Pipe()
        self._proc = _spawn.Process(target=self.target, args=(child, str(self.folder), self.onnx_file),
                                    daemon=True, name="datacool-ner")
        with _without_datacool_environment():
            self._proc.start()
        child.close()
        self._conn = parent
        kind, value = self._receive(timeout=LOAD_TIMEOUT, on_death="model_load_failed")
        if kind != "ready":
            self._stop()
            _errors[self.key] = value
            raise NerUnavailable(value)
        _errors.pop(self.key, None)
        self.load_seconds, self.starts = value, self.starts + 1

    def _receive(self, timeout: float | None, on_death: str) -> tuple[str, object]:
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            try:
                if self._conn.poll(0.1):
                    return self._conn.recv()
            except (EOFError, OSError):
                pass
            else:
                if self._proc.is_alive() and (deadline is None or time.monotonic() < deadline):
                    continue
            self._stop(crashed=True)
            raise NerUnavailable(on_death)

    def _stop(self, crashed: bool = False) -> None:
        # Cleared only once the process has ended: ``loaded`` never says false
        # while the memory is still held.
        proc, conn = self._proc, self._conn
        if conn is not None:
            if not crashed:
                try:
                    conn.send(("stop",))
                except (OSError, ValueError):
                    pass
            conn.close()
        if proc is not None:
            proc.join(5)
            if proc.is_alive():
                proc.kill()
                proc.join(5)
        self._proc, self._conn = None, None

    def unload_if_idle(self, now: float) -> bool:
        if self.idle_seconds <= 0 or not self.loaded:
            return False
        with _activity_lock:
            if _activity or self._holders or now - self.last_used < self.idle_seconds:
                return False
        if not self._lock.acquire(blocking=False):  # a load or a detection is running
            return False
        try:
            with _activity_lock:
                if _activity or self._holders:
                    return False
            self._stop()
            return True
        finally:
            self._lock.release()

    def shutdown(self) -> None:
        with self._lock:
            self._stop()
