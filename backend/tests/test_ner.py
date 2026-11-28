"""NER engine: degraded mode, windows, and the real GLiNER model when installed."""

import os
from pathlib import Path

import pytest
from helpers import export, process, upload

from datacool.ner.download import is_installed
from datacool.recognizers.gliner import GlinerRecognizer, windows

MODELS = Path(os.environ.get("DATACOOL_TEST_MODELS_DIR", "/tmp/claude-501/models"))
TEXT = "Bonjour Siobhan, la réponse de Wojciech Kowalczyk sur le litige Delmont est arrivée.\n"


@pytest.mark.real_ner
def test_missing_model_blocks_documents_and_export(client, project):
    pid = project["id"]
    upload(client, pid, "a.txt", TEXT.encode())
    summary = process(client, pid)
    assert summary["detection"]["degraded"] is True
    assert summary["detection"]["ner_reason"] == "model_not_installed"
    assert summary["documents"]["ready"] == 0 and summary["documents"]["exception"] == 1
    issue = client.get(f"/api/v1/projects/{pid}/issues").json()[0]
    assert issue["code"] == "ner_unavailable"
    assert "accept_as_is" not in issue["actions"]  # no bypass
    assert export(client, pid)["file_count"] == 0
    health = client.get("/api/v1/health").json()
    assert health["ner"]["available"] is False


def test_default_policies_require_ner(client):
    pid = client.post("/api/v1/projects", json={"name": "x"}).json()["id"]
    assert client.get(f"/api/v1/projects/{pid}/summary").json()["detection"]["ner_required"] is True


def test_windows_cover_long_text_with_overlap_and_offsets():
    text = " ".join(f"mot{i}" for i in range(500))
    ws = windows(text, size=180, overlap=40)
    assert len(ws) == 4
    for w in ws:
        assert text[w.start:w.start + len(w.text)] == w.text
    assert ws[1].start < ws[0].start + len(ws[0].text)  # overlap
    assert ws[-1].start + len(ws[-1].text) == len(text)


class _FakeModel:
    """Returns one entity per window at a fixed word, to check offset mapping and merging."""

    def inference(self, texts, labels, **kwargs):  # type: ignore[no-untyped-def]
        out = []
        for t in texts:
            i = t.find("Kowalczyk")
            out.append([{"start": i, "end": i + 9, "label": "person", "score": 0.9}] if i >= 0 else [])
        return out


def test_offsets_are_mapped_back_and_overlap_duplicates_merged():
    words = [f"w{i}" for i in range(300)]
    words[160] = "Kowalczyk"  # inside the overlap of windows 1 and 2
    text = " ".join(words)
    spans = GlinerRecognizer(_FakeModel(), "fake").analyze(text, "fr")
    assert len(spans) == 1 and text[spans[0].start:spans[0].end] == "Kowalczyk"


needs_model = pytest.mark.skipif(not is_installed(MODELS, "gliner_multi-v2.1"),
                                 reason="modèle GLiNER non installé (datacool models download)")


@pytest.mark.real_ner
@needs_model
def test_real_gliner_detects_unknown_names_offline(client, project, settings, monkeypatch):
    monkeypatch.setattr(settings, "models_dir", MODELS)
    pid = project["id"]
    upload(client, pid, "a.txt", TEXT.encode())
    summary = process(client, pid)
    assert summary["detection"] == {**summary["detection"], "degraded": False, "ner_available": True}
    values = {e["value"] for e in client.get(f"/api/v1/projects/{pid}/entities").json()}
    assert {"Siobhan", "Wojciech Kowalczyk"} <= values  # missed by the heuristics alone
    exp = export(client, pid)
    assert exp["file_count"] == 1


@pytest.mark.real_ner
@needs_model
def test_real_gliner_protects_a_transmission(client, project, settings, monkeypatch):
    monkeypatch.setattr(settings, "models_dir", MODELS)
    r = client.post(f"/api/v1/projects/{project['id']}/transmissions",
                    json={"text": "Peux-tu résumer l'échange entre Siobhan et Wojciech Kowalczyk au sujet de Logidis ?"})
    assert r.status_code == 201, r.text
    out = r.json()["text"]
    for name in ("Siobhan", "Wojciech", "Kowalczyk", "Logidis"):
        assert name not in out
    assert "gliner_multi-v2.1" in r.json()["engines"]
