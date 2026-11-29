"""GLiNER engine: one local child process per model, started at the first
detection that needs it and stopped after ``ner_idle_seconds`` of inactivity
(0 = never), never during a detection or a document job (ADR 0019).

The parent never imports gliner or torch, and nothing here loads a model
just to answer a status question: ``status`` reads the disk and the process
table only.
"""

import importlib.util
import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from datacool.ner.catalog import split_variant
from datacool.ner.download import is_installed, onnx_installed, point_config_to_local_encoder
from datacool.ner.process import Engine, NerUnavailable, _errors, activity

os.environ["HF_HUB_OFFLINE"] = "1"  # inherited by the child, which sets it again
os.environ["TRANSFORMERS_OFFLINE"] = "1"

__all__ = ["Engine", "NerStatus", "NerUnavailable", "activity", "get_engine", "shutdown_all", "status"]

_lock = threading.Lock()
# Keyed by (folder, model): the same model name in two folders is two models.
_engines: dict[tuple[str, str], Engine] = {}
_reaper: threading.Thread | None = None


@dataclass(frozen=True)
class NerStatus:
    available: bool
    model: str
    reason: str | None = None
    load_seconds: float | None = None
    loaded: bool = False


def _key(models_dir: Path, name: str) -> tuple[str, str]:
    return str(Path(models_dir).resolve()), name


def _unavailable_reason(models_dir: Path, name: str) -> str | None:
    """What prevents loading, from the disk alone (no import of gliner)."""
    if os.environ.get("DATACOOL_NER", "").lower() == "off":
        return "ner_disabled"
    base, onnx_file = split_variant(name)
    if not (onnx_installed(models_dir, base, onnx_file) if onnx_file else is_installed(models_dir, name)):
        return "model_not_installed"
    needed = ("gliner", "onnxruntime") if onnx_file else ("gliner",)
    if any(importlib.util.find_spec(m) is None for m in needed):
        return "ner_dependencies_missing"
    return None


def get_engine(models_dir: Path, name: str, idle_seconds: int = 0) -> Engine:
    """The engine for this model, without starting it; NerUnavailable if it
    cannot run here. ``idle_seconds``: the latest caller's setting wins."""
    reason = _unavailable_reason(models_dir, name)
    if reason:
        raise NerUnavailable(reason)
    key = _key(models_dir, name)
    with _lock:
        engine = _engines.get(key)
        if engine is None:
            base, onnx_file = split_variant(name)
            folder = Path(models_dir) / (f"{base}-onnx" if onnx_file else name)
            if onnx_file is None:
                point_config_to_local_encoder(folder)
            engine = _engines[key] = Engine(key, folder, onnx_file)
        engine.idle_seconds = idle_seconds
        if idle_seconds > 0:
            _start_reaper()
    return engine


def _start_reaper() -> None:
    global _reaper
    if _reaper is None or not _reaper.is_alive():
        _reaper = threading.Thread(target=_reap, daemon=True, name="datacool-ner-idle")
        _reaper.start()


def _reap() -> None:
    while True:
        with _lock:
            engines = list(_engines.values())
        idle = [e.idle_seconds for e in engines if e.idle_seconds > 0]
        time.sleep(min(5.0, max(0.05, min(idle, default=20) / 4)))
        for engine in engines:
            engine.unload_if_idle(time.monotonic())


def status(models_dir: Path, name: str) -> NerStatus:
    """Available = installed and loadable (no recorded load failure); loaded =
    a child process is running. Never starts a load."""
    reason = _unavailable_reason(models_dir, name)
    if reason:
        return NerStatus(False, name, reason)
    key = _key(models_dir, name)
    with _lock:
        engine = _engines.get(key)
    if engine is not None and engine.loaded:
        return NerStatus(True, name, None, engine.load_seconds, True)
    failure = _errors.get(key)
    return NerStatus(failure is None, name, failure, engine.load_seconds if engine else None, False)


def shutdown_all() -> None:
    with _lock:
        engines = list(_engines.values())
    for engine in engines:
        engine.shutdown()
