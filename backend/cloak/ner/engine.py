"""GLiNER engine, loaded once per process and shared by every job.

The hub is forced offline before any import: a missing file raises instead
of triggering a download during document processing.
"""

import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from cloak.ner.download import is_installed, point_config_to_local_encoder

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

_lock = threading.Lock()
_loaded: dict[str, object] = {}
_errors: dict[str, str] = {}


class NerUnavailable(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code  # model_not_installed | ner_dependencies_missing | model_load_failed | ner_disabled


@dataclass(frozen=True)
class NerStatus:
    available: bool
    model: str
    reason: str | None = None
    load_seconds: float | None = None


_load_times: dict[str, float] = {}


def get_model(models_dir: Path, name: str):  # type: ignore[no-untyped-def]
    """The loaded model, or NerUnavailable with a stable code."""
    if os.environ.get("CLOAK_NER", "").lower() == "off":
        raise NerUnavailable("ner_disabled")
    with _lock:
        if name in _loaded:
            return _loaded[name]
        if not is_installed(models_dir, name):
            raise NerUnavailable("model_not_installed")
        try:
            from gliner import GLiNER
            from transformers.utils import logging as hf_logging

            # Silences a transformers warning about a Mistral tokenizer regex that
            # does not apply to mDeBERTa (identical tokens checked, ADR 0008).
            hf_logging.set_verbosity_error()
        except ImportError as exc:
            raise NerUnavailable("ner_dependencies_missing") from exc
        folder = models_dir / name
        try:
            point_config_to_local_encoder(folder)
            started = time.monotonic()
            model = GLiNER.from_pretrained(str(folder), local_files_only=True,
                                           map_location="cpu")
            model.eval()
        except Exception as exc:  # corrupt or incompatible files: a code, never the message
            _errors[name] = "model_load_failed"
            raise NerUnavailable("model_load_failed") from exc
        _load_times[name] = round(time.monotonic() - started, 1)
        _loaded[name] = model
        return model


def status(models_dir: Path, name: str, *, load: bool = False) -> NerStatus:
    if load:
        try:
            get_model(models_dir, name)
        except NerUnavailable as exc:
            return NerStatus(False, name, exc.code)
    if name in _loaded:
        return NerStatus(True, name, None, _load_times.get(name))
    if os.environ.get("CLOAK_NER", "").lower() == "off":
        return NerStatus(False, name, "ner_disabled")
    if not is_installed(models_dir, name):
        return NerStatus(False, name, "model_not_installed")
    return NerStatus(True, name, _errors.get(name))
