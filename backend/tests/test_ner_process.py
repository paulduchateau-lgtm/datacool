"""NER child process (ADR 0019), with the fake worker: real processes and
pipes, no model. Unload after inactivity, reload on demand, one process for
concurrent requests, crash mid-detection, never unloaded when idle = 0 or
during a job, health without loading, isolation of the child."""

import json
import os
import signal
import threading
import time

import fake_ner_worker
import pytest

from datacool.ner import engine, worker
from datacool.ner.engine import NerUnavailable

V1 = "/api/v1"
pytestmark = pytest.mark.ner_process


@pytest.fixture
def fake(monkeypatch, tmp_path, settings):
    """Every engine runs the fake worker; the model counts as installed."""
    starts = tmp_path / "starts.log"
    monkeypatch.setenv("FAKE_NER_STARTS", str(starts))
    monkeypatch.setattr(worker, "serve", fake_ner_worker.serve)
    monkeypatch.setattr(engine, "_unavailable_reason", lambda models_dir, name: None)
    monkeypatch.setattr(engine, "point_config_to_local_encoder", lambda folder: None)
    monkeypatch.setattr(settings, "models_dir", tmp_path / "models")
    yield lambda: starts.read_text().split() if starts.exists() else []
    engine.shutdown_all()
    engine._engines.clear()
    engine._errors.clear()


def _engine(settings, idle: int = 0):  # type: ignore[no-untyped-def]
    return engine.get_engine(settings.model_root, "gliner_multi-v2.1", idle)


def _until(condition, timeout: float = 10.0) -> bool:  # type: ignore[no-untyped-def]
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.05)
    return False


def _transmit(client, pid, text):  # type: ignore[no-untyped-def]
    return client.post(f"{V1}/projects/{pid}/transmissions", json={"text": text})


def test_unloads_after_inactivity_and_reloads_on_demand(client, project, settings, fake, monkeypatch):
    monkeypatch.setattr(settings, "ner_idle_seconds", 1)
    r = _transmit(client, project["id"], "Réunion avec Claire Moreau.")
    assert r.status_code == 201, r.text
    assert "Claire Moreau" not in r.json()["text"]  # found by the child process
    assert client.get(f"{V1}/health").json()["ner"]["loaded"] is True
    assert _until(lambda: client.get(f"{V1}/health").json()["ner"]["loaded"] is False)
    first = fake()
    assert len(first) == 1 and not _pid_alive(int(first[0]))  # the process is gone, memory with it
    r = _transmit(client, project["id"], "Puis avec Hugo Martin.")
    assert r.status_code == 201 and "Hugo Martin" not in r.json()["text"]
    assert len(fake()) == 2


def test_concurrent_requests_during_a_load_share_one_process(settings, fake, monkeypatch):
    monkeypatch.setenv("FAKE_NER_LOAD_DELAY", "1.5")
    eng, results, errors = _engine(settings), [], []

    def call(n: int) -> None:
        try:
            results.append(eng.inference([f"Note pour Claire Moreau {n}"], ["person"], threshold=0.5))
        except NerUnavailable as exc:
            errors.append(exc.code)

    threads = [threading.Thread(target=call, args=(n,)) for n in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert errors == [] and len(results) == 6  # they waited, none failed
    assert len(fake()) == 1


def test_child_killed_mid_detection_fails_closed_then_recovers(client, project, settings, fake):
    eng = _engine(settings)
    eng.ensure_started()
    pid = eng.pid
    killer = threading.Thread(target=lambda: (time.sleep(0.5), os.kill(pid, signal.SIGKILL)))
    killer.start()
    r = _transmit(client, project["id"], "Contrat de Claire Moreau __hang__")
    killer.join()
    assert r.status_code == 503
    body = r.json()
    assert body["error"]["code"] == "privacy_engine_unavailable"
    assert body["error"]["details"]["reason"] == "ner_worker_crashed"
    assert "Claire" not in r.text and "text" not in body  # nothing of the text comes back
    r = _transmit(client, project["id"], "Contrat de Claire Moreau.")
    assert r.status_code == 201 and "Claire Moreau" not in r.json()["text"]
    assert eng.pid != pid and len(fake()) == 2


def test_idle_zero_never_unloads(settings, fake):
    eng = _engine(settings, idle=0)
    eng.ensure_started()
    eng.last_used -= 3600
    engine._start_reaper()
    time.sleep(0.5)
    assert eng.loaded and eng.unload_if_idle(time.monotonic()) is False


def test_never_unloaded_during_a_job_or_a_detection(settings, fake):
    eng = _engine(settings, idle=1)
    eng.ensure_started()
    eng.last_used -= 3600
    with engine.activity():  # a document job is running
        assert eng.unload_if_idle(time.monotonic()) is False
    with eng.hold():  # a detection is running
        assert eng.unload_if_idle(time.monotonic()) is False
    later = time.monotonic() + 3600  # the end of a detection counts as use: idle time restarts
    assert eng.loaded and eng.unload_if_idle(later) is True and not eng.loaded


def test_health_does_not_start_a_load(client, settings, fake):
    ner = client.get(f"{V1}/health").json()["ner"]
    assert ner == {"model": "gliner_multi-v2.1", "available": True, "reason": None, "loaded": False}
    time.sleep(0.3)
    assert fake() == [] and engine._engines == {}


def test_load_failure_is_reported_and_fails_closed(client, project, fake, monkeypatch):
    monkeypatch.setenv("FAKE_NER_FAIL_LOAD", "1")
    r = _transmit(client, project["id"], "Réunion avec Claire Moreau.")
    assert r.status_code == 503 and r.json()["error"]["details"]["reason"] == "model_load_failed"
    ner = client.get(f"{V1}/health").json()["ner"]
    assert ner["available"] is False and ner["reason"] == "model_load_failed" and ner["loaded"] is False


def test_child_is_isolated(settings, fake, monkeypatch):
    monkeypatch.setenv("DATACOOL_MASTER_KEY_HEX", "ab" * 32)
    [[probe]] = _engine(settings).inference(["__probe__"], ["person"], threshold=0.5)
    seen = json.loads(probe["label"])
    assert seen == {"network": "blocked", "hf_offline": "1", "datacool_env": []}
    assert os.environ["DATACOOL_MASTER_KEY_HEX"] == "ab" * 32  # restored in the parent


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True
