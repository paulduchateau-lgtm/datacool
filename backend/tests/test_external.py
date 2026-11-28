"""Entities pushed by a client application under its own identifiers."""

from helpers import export, export_files, process, upload
from test_accounts import ADMIN, _account, _as, server  # noqa: F401  (fixture)

V1 = "/api/v1"


def _put(c, pid, source, ext_id, **body):
    return c.put(f"{V1}/projects/{pid}/entities/external/{source}/{ext_id}", json=body)


def _transmit(c, pid, text):
    r = c.post(f"{V1}/projects/{pid}/transmissions", json={"text": text})
    assert r.status_code == 201, r.text
    return r.json()


def test_upsert_is_idempotent_and_pushed_values_are_detected(client, project):
    pid = project["id"]
    first = _put(client, pid, "mission-os", "org-42", category="ORG", value="Logidis", aliases=["LGD Services"]).json()
    again = _put(client, pid, "mission-os", "org-42", category="ORG", value="Logidis", aliases=["LGD Services"]).json()
    assert first["created"] and not again["created"] and first["pseudonym"] == again["pseudonym"]
    assert first["aliases_added"] == 1 and again["aliases_added"] == 0
    # Never seen in any document, found anyway, alias included, with the pushed pseudonym.
    out = _transmit(client, pid, "Point avec Logidis, puis relance de LGD Services.")["text"]
    assert "Logidis" not in out and "LGD" not in out and out.count(first["pseudonym"]) == 2
    upload(client, pid, "note.txt", "Contrat Logidis renouvelé.".encode())
    process(client, pid)
    doc = next(iter(export_files(client, pid, export(client, pid)["id"]).values()))
    assert first["pseudonym"] in doc and "Logidis" not in doc


def test_value_already_known_keeps_its_pseudonym(client, project):
    pid = project["id"]
    body = _transmit(client, pid, "Note sur Jean Dupont.")
    known = next(e["pseudonym"] for e in body["entities"] if e["category"] == "PER")
    pushed = _put(client, pid, "mission-os", "per-104", category="PER", value="Jean Dupont").json()
    assert pushed["pseudonym"] == known and not pushed["homonym_of"]


def test_homonyms_are_never_merged(client, project):
    pid = project["id"]
    a = _put(client, pid, "mission-os", "per-1", category="PER", value="Marc Dupont").json()
    b = _put(client, pid, "mission-os", "per-2", category="PER", value="Marc Dupont").json()
    assert a["pseudonym"] != b["pseudonym"] and b["homonym_of"] == a["entity_id"]


def test_rename_keeps_pseudonym_and_old_versions_restore_old_value(client, project):
    pid = project["id"]
    pushed = _put(client, pid, "mission-os", "org-7", category="ORG", value="Transalp Logistique").json()
    old = _transmit(client, pid, "Facture de Transalp Logistique.")
    renamed = _put(client, pid, "mission-os", "org-7", category="ORG", value="Transalp Group").json()
    assert renamed["renamed"] and renamed["pseudonym"] == pushed["pseudonym"]
    new = _transmit(client, pid, "Facture de Transalp Group, ex Transalp Logistique.")
    assert "Transalp" not in new["text"] and new["text"].count(pushed["pseudonym"]) == 2  # old name = alias
    answer = f"{pushed['pseudonym']} a payé."
    restore = lambda t: client.post(f"{V1}/projects/{pid}/transmissions/{t['transmission_id']}/restore",  # noqa: E731
                                    json={"text": answer}).json()["text"]
    assert restore(old) == "Transalp Logistique a payé."
    assert restore(new) == "Transalp Group a payé."


def test_conflicts_detach_and_encryption(client, project, settings):
    pid = project["id"]
    _put(client, pid, "mission-os", "per-9", category="PER", value="Claire Moreau")
    r = _put(client, pid, "mission-os", "per-9", category="ORG", value="Claire Moreau")
    assert r.status_code == 409 and r.json()["error"]["code"] == "category_mismatch"
    other = _put(client, pid, "mission-os", "per-10", category="PER", value="Inès Rousseau",
                 aliases=["Claire Moreau"]).json()
    assert other["alias_conflicts"] == 1  # another entity's value is never taken as an alias
    listed = client.get(f"{V1}/projects/{pid}/entities", params={"external_source": "mission-os"}).json()
    assert {r["id"] for e in listed for r in e["external_refs"]} == {"per-9", "per-10"}
    assert client.delete(f"{V1}/projects/{pid}/entities/external/mission-os/per-9").status_code == 204
    assert client.get(f"{V1}/projects/{pid}/entities/external/mission-os/per-9").status_code == 404
    raw = b"".join(p.read_bytes() for p in settings.data_dir.rglob("*") if p.is_file())
    assert b"per-10" not in raw and b"Rousseau" not in raw


def test_clients_only_see_their_own_identifiers(server):  # noqa: F811
    pid = server.post(f"{V1}/projects", json={"name": "x"}, headers=_as(ADMIN)).json()["id"]
    mos = _account(server, "mission-os", ["transmit", "registry:write"])
    gateway = _account(server, "llm-gateway", ["transmit"])
    r = server.put(f"{V1}/projects/{pid}/entities/external/mission-os/per-104",
                   json={"category": "PER", "value": "Jean Dupont"}, headers=_as(mos))
    assert r.status_code == 200
    server.put(f"{V1}/projects/{pid}/entities/external/crm/c-55", json={"category": "PER", "value": "Jean Dupont"},
               headers=_as(ADMIN))
    text = {"text": "Note sur Jean Dupont."}
    seen = server.post(f"{V1}/projects/{pid}/transmissions", json=text, headers=_as(mos)).json()["entities"]
    assert seen[0]["external_refs"] == [{"source": "mission-os", "id": "per-104"}]
    seen = server.post(f"{V1}/projects/{pid}/transmissions", json=text, headers=_as(gateway)).json()["entities"]
    assert seen[0]["external_refs"] == []
    r = server.get(f"{V1}/projects/{pid}/entities/external/mission-os/per-104", headers=_as(mos))
    assert r.status_code == 403  # reading the value needs registry:read
