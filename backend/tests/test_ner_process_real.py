"""Real GLiNER in its child process (ADR 0019): memory of the parent and of
the child before the load, once loaded, after the unload; reload time.

The figures are printed as JSON (``pytest -s``) and, if DATACOOL_MEASURE_OUT
is set, written to that file. Only the qualitative facts are asserted: the
parent never holds the model, the child's memory goes away with it.
"""

import json
import os
import subprocess
import sys
import time

import pytest
from test_ner import MODELS, TEXT, needs_model

from datacool.ner import engine

pytestmark = [pytest.mark.real_ner, needs_model]
MODEL = os.environ.get("DATACOOL_MEASURE_MODEL", "gliner_multi-v2.1")


def _rss_mb(pid: int | None) -> float | None:
    if pid is None:
        return None
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return round(int(out) / 1024, 1) if out else None


def _infer(eng, measures: dict, key: str) -> None:  # type: ignore[no-untyped-def]
    """Detection quality is the benchmark's job (docs/BENCHMARK.md); here, the
    protocol: one answer per text. People found are recorded, not asserted."""
    started = time.monotonic()
    result = eng.inference([TEXT] * 8, ["person", "organization"], threshold=0.5)
    measures[key] = round(time.monotonic() - started, 2)
    assert len(result) == 8
    measures.setdefault("persons_found", sum(e["label"] == "person" for e in result[0]))


def test_memory_is_given_back_after_unload():
    engine.shutdown_all()
    engine._engines.clear()
    me = os.getpid()
    measures: dict = {"model": MODEL, "before": {"parent_mb": _rss_mb(me), "child_mb": None}}
    eng = engine.get_engine(MODELS, MODEL, idle_seconds=2)

    started = time.monotonic()
    eng.ensure_started()
    measures["first_load_s"] = round(time.monotonic() - started, 1)
    _infer(eng, measures, "first_inference_s")
    child = eng.pid
    measures["loaded"] = {"parent_mb": _rss_mb(me), "child_mb": _rss_mb(child)}
    assert "torch" not in sys.modules and "gliner" not in sys.modules  # the model lives in the child only

    deadline = time.monotonic() + 30
    while eng.loaded and time.monotonic() < deadline:  # the idle reaper stops it
        time.sleep(0.1)
    assert not eng.loaded
    measures["after_unload"] = {"parent_mb": _rss_mb(me), "child_mb": _rss_mb(child)}
    assert measures["after_unload"]["child_mb"] is None  # process gone: its memory is back

    started = time.monotonic()
    _infer(eng, measures, "reload_inference_s")  # restarts the child on demand
    measures["reload_total_s"] = round(time.monotonic() - started, 1)
    measures["reload_load_s"] = eng.load_seconds
    measures["reloaded"] = {"parent_mb": _rss_mb(me), "child_mb": _rss_mb(eng.pid)}
    assert eng.starts == 2
    engine.shutdown_all()
    engine._engines.clear()

    print(json.dumps(measures, ensure_ascii=False))
    if os.environ.get("DATACOOL_MEASURE_OUT"):
        with open(os.environ["DATACOOL_MEASURE_OUT"], "a") as fh:
            fh.write(json.dumps(measures, ensure_ascii=False) + "\n")
