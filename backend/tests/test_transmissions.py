"""Text transmissions: pseudonymise text without a file, fail closed, restore."""

import pytest
from helpers import export, export_files, process, upload

V1 = "/api/v1"
PROMPT = ("Résume la position de Jean Dupont (jean.dupont@aquitaine-industrie.example) sur le Projet Horizon : "
          "budget de 312 450 € HT. Clé : api_key = \"sk_live_51HxyzABCDEF1234567890\".")


def _transmit(client, pid, text, **extra):
    return client.post(f"{V1}/projects/{pid}/transmissions", json={"text": text, **extra})


def test_text_is_pseudonymised_without_storing_it(client, project, settings):
    pid = project["id"]
    r = _transmit(client, pid, PROMPT, context={"client": "mission-os", "conversation": "c-981"})
    assert r.status_code == 201, r.text
    body = r.json()
    out = body["text"]
    for original in ("Jean Dupont", "jean.dupont@", "Horizon", "312 450", "sk_live"):
        assert original not in out and original not in r.text
    assert "[supprimé]" in out and "[montant : entre 100 k€ et 500 k€]" in out
    assert {e["category"] for e in body["entities"]} >= {"PER", "MAIL", "PRJ"}
    assert all(set(e) == {"pseudonym", "category", "external_refs"} for e in body["entities"])  # no value
    assert all(e["external_refs"] == [] for e in body["entities"])
    meta = client.get(f"{V1}/projects/{pid}/transmissions/{body['transmission_id']}").json()
    assert meta["status"] == "passed" and meta["context"] == {"client": "mission-os", "conversation": "c-981"}
    assert "text" not in meta
    raw = b"".join(p.read_bytes() for p in settings.data_dir.rglob("*") if p.is_file())
    assert b"Jean Dupont" not in raw and b"sk_live" not in raw and b"Horizon" not in raw


def test_same_pseudonyms_across_conversations_and_documents(client, project):
    pid = project["id"]
    first = _transmit(client, pid, "Note sur Jean Dupont.").json()["text"]
    second = _transmit(client, pid, "Relance : Jean Dupont attend.").json()["text"]
    token = first.split()[-1].rstrip(".")
    assert token.startswith("[[PER_") and token in second
    upload(client, pid, "cr.txt", "Compte rendu : Jean Dupont présent.".encode())
    process(client, pid)
    doc = next(iter(export_files(client, pid, export(client, pid)["id"]).values()))
    assert token in doc  # one registry for documents and transmissions


def test_answer_is_restored_by_transmission_or_version(client, project):
    pid = project["id"]
    body = _transmit(client, pid, PROMPT).json()
    person = next(e["pseudonym"] for e in body["entities"] if e["category"] == "PER")
    answer = f"{person} soutient le projet. Montant : [montant : entre 100 k€ et 500 k€]."
    r = client.post(f"{V1}/projects/{pid}/transmissions/{body['transmission_id']}/restore", json={"text": answer})
    assert r.json()["text"].startswith("Jean Dupont soutient")
    assert [i["code"] for i in r.json()["issues"]] == ["non_restorable_amount"]
    r = client.post(f"{V1}/projects/{pid}/restore", json={"text": answer, "mapping_version": body["mapping_version"]})
    assert r.json()["text"].startswith("Jean Dupont soutient")
    r = client.post(f"{V1}/projects/{pid}/restore",
                    json={"text": answer, "mapping_version": 1, "export_id": "0" * 32})
    assert r.json()["error"]["code"] == "restore_reference_required"


@pytest.mark.real_ner
def test_engine_unavailable_fails_closed(client, project):
    pid = project["id"]
    r = _transmit(client, pid, PROMPT)
    assert r.status_code == 503
    err = r.json()["error"]
    assert err["code"] == "privacy_engine_unavailable" and err["details"]["reason"] == "model_not_installed"
    assert "Jean Dupont" not in r.text and "text" not in r.json()
    restore = client.post(f"{V1}/projects/{pid}/transmissions/{err['details']['transmission_id']}/restore",
                          json={"text": "x"})
    assert restore.status_code == 409 and restore.json()["error"]["code"] == "transmission_not_restorable"


def test_blocking_check_refuses_without_returning_text(client, project, monkeypatch):
    from datacool.exports import control

    monkeypatch.setattr(control, "check", lambda *a, **k: [("known_value_in_output", "blocking", {"category": "PER"})])
    r = _transmit(client, project["id"], PROMPT)
    assert r.status_code == 422 and r.json()["error"]["code"] == "transmission_blocked"
    assert r.json()["error"]["details"]["checks"][0]["code"] == "known_value_in_output"
    assert "Jean Dupont" not in r.text and "[[PER_" not in r.text


def test_limits_and_context_validation(client, project, monkeypatch):
    from datacool.transmissions import service

    pid = project["id"]
    monkeypatch.setattr(service, "MAX_CHARACTERS", 50)
    r = _transmit(client, pid, "x" * 60)
    assert r.status_code == 413 and r.json()["error"]["code"] == "text_too_large"
    r = _transmit(client, pid, "Bonjour.", context={"note": "texte libre interdit"})
    assert r.status_code == 422 and "texte libre" not in r.text


def test_transmission_is_idempotent(client, project):
    key = {"Idempotency-Key": "transmission-0001"}
    a = client.post(f"{V1}/projects/{project['id']}/transmissions", json={"text": "Note sur Claire Moreau."}, headers=key)
    b = client.post(f"{V1}/projects/{project['id']}/transmissions", json={"text": "Note sur Claire Moreau."}, headers=key)
    assert a.json() == b.json() and b.headers["idempotent-replayed"] == "true"
