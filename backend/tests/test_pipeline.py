"""End-to-end: import → process → export → restore, on fictional text."""

import re

from helpers import export, export_files, process, upload

CR = """# Comité du 12 mars 2026

Étaient présents : Jean Dupont, directeur, et Claire Moreau (Aquitaine Industrie SAS).

M. Dupont confirme le report. Contact : jean.dupont@aquitaine-industrie.example, +33 5 56 00 41 12.

Le fournisseur Métallerie Garonne a facturé 312 450 € HT sur le compte FR7630006000011234567890189.

api_key = "sk_live_51HxyzABCDEF1234567890"
"""

NOTE = "Note interne : Jean Dupont et Claire Moreau valident le Projet Horizon. SIREN 732829320.\n"

TOKEN = re.compile(r"\[\[(PER|ORG|PRJ|MAIL|TEL|REF)_[0-9A-F]{6}\]\]")


def _setup(client, project):
    pid = project["id"]
    upload(client, pid, "cr.md", CR.encode())
    upload(client, pid, "note.txt", NOTE.encode())
    return pid, process(client, pid)


def test_processing_summary(client, project):
    _, summary = _setup(client, project)
    assert summary["documents"]["ready"] == 2
    assert summary["problems"]["count"] == 0
    assert summary["entities"]["PER"] >= 2


def test_export_replaces_values_consistently_and_deletes_secrets(client, project):
    pid, _ = _setup(client, project)
    exp = export(client, pid)
    assert exp["validation_status"] == "passed", exp["report"]
    files = export_files(client, pid, exp["id"])
    assert len(files) == 2
    text = "\n".join(files.values())
    for original in ("Jean Dupont", "Claire Moreau", "Métallerie Garonne", "jean.dupont@", "41 12",
                     "FR7630006000011234567890189", "732829320", "sk_live", "Horizon", "312 450"):
        assert original not in text, original
    assert "[supprimé]" in text  # API key: deleted, never mapped
    assert "[montant : entre 100 k€ et 500 k€]" in text
    cr = next(v for k, v in files.items() if k.startswith("01"))
    note = next(v for k, v in files.items() if k.startswith("02"))
    jean_in_cr = re.search(r"présents : (\[\[PER_[0-9A-F]{6}\]\])", cr).group(1)
    assert note.startswith(f"Note interne : {jean_in_cr}")  # same person, same pseudonym across files
    assert "12 mars 2026" in cr  # DATE kept in clear by the default policy


def test_mappings_never_in_export(client, project):
    pid, _ = _setup(client, project)
    files = export_files(client, pid, export(client, pid)["id"])
    assert all(name.endswith(".md") for name in files)
    assert not any("Jean Dupont" in v for v in files.values())


def test_partial_name_gets_distinct_token_and_suggestion(client, project):
    pid, _ = _setup(client, project)
    entities = client.get(f"/api/v1/projects/{pid}/entities", params={"category": "PER"}).json()
    partial = next(e for e in entities if e["value"] == "Dupont")
    full = next(e for e in entities if e["value"] == "Jean Dupont")
    assert partial["partial"] and partial["pseudonym"] != full["pseudonym"]
    assert [s["candidate_id"] for s in partial["suggestions"]] == [full["id"]]


def test_merge_is_kept_and_old_export_stays_restorable(client, project):
    pid, _ = _setup(client, project)
    first = export(client, pid)
    entities = client.get(f"/api/v1/projects/{pid}/entities", params={"category": "PER"}).json()
    partial = next(e for e in entities if e["value"] == "Dupont")
    full = next(e for e in entities if e["value"] == "Jean Dupont")
    r = client.post(f"/api/v1/projects/{pid}/entities/{partial['id']}/merge", json={"target_id": full["id"]})
    assert r.status_code == 204
    second = export(client, pid)
    cr2 = next(v for k, v in export_files(client, pid, second["id"]).items() if k.startswith("01"))
    assert f"M. {full['pseudonym']}" in cr2
    # The old pseudonym of "Dupont" still restores with the first export's version.
    r = client.post(f"/api/v1/projects/{pid}/restore",
                    json={"text": f"Selon {partial['pseudonym']}, voir {full['pseudonym']}.", "export_id": first["id"]})
    assert r.json()["text"] == "Selon Dupont, voir Jean Dupont."


def test_restoration_reports_unknown_altered_and_ranges(client, project, other_project):
    pid, _ = _setup(client, project)
    exp = export(client, pid)
    full = next(e for e in client.get(f"/api/v1/projects/{pid}/entities").json() if e["value"] == "Jean Dupont")
    hexa = full["pseudonym"][6:12]
    upload(client, other_project, "x.txt", b"Contact Karim Benali.")
    process(client, other_project)
    foreign = client.get(f"/api/v1/projects/{other_project}/entities").json()[0]["pseudonym"]
    answer = (f"{full['pseudonym']} doit valider. [PER_{hexa}] aussi. [[PER_000000]] inconnu. "
              f"{foreign} vient d'ailleurs. Budget [montant : entre 100 k€ et 500 k€].")
    body = client.post(f"/api/v1/projects/{pid}/restore", json={"text": answer, "export_id": exp["id"]}).json()
    assert body["text"].startswith("Jean Dupont doit valider.")
    codes = sorted(i["code"] for i in body["issues"])
    assert codes == ["altered_token", "non_restorable_amount", "other_project_token", "unknown_token"]
    assert "Karim" not in body["text"]  # a foreign token is never resolved


def test_projects_do_not_share_pseudonyms(client, project, other_project):
    for pid in (project["id"], other_project):
        upload(client, pid, "n.txt", NOTE.encode())
        process(client, pid)
    a = {e["value"]: e["pseudonym"] for e in client.get(f"/api/v1/projects/{project['id']}/entities").json()}
    b = {e["value"]: e["pseudonym"] for e in client.get(f"/api/v1/projects/{other_project}/entities").json()}
    assert a["Jean Dupont"] != b["Jean Dupont"]


def test_homonym_split_gets_its_own_pseudonym(client, project):
    pid, _ = _setup(client, project)
    full = next(e for e in client.get(f"/api/v1/projects/{pid}/entities").json() if e["value"] == "Jean Dupont")
    from datacool.db import session_factory
    from datacool.entity_resolution.models import EntityOccurrence

    with session_factory()() as s:
        occ = s.query(EntityOccurrence).filter_by(entity_id=full["id"]).first()
    r = client.post(f"/api/v1/projects/{pid}/occurrences/{occ.id}/split")
    assert r.status_code == 200
    names = [e for e in client.get(f"/api/v1/projects/{pid}/entities").json() if e["value"] == "Jean Dupont"]
    assert len({e["pseudonym"] for e in names}) == 2


def test_dictionary_is_fed_programmatically_and_used(client, project):
    pid = project["id"]
    r = client.post(f"/api/v1/projects/{pid}/dictionary", json={"source": "crm-export", "terms": [
        {"category": "ORG", "value": "Logidis", "external_id": "org-42"},
        {"category": "ORG", "value": "logidis"},  # duplicate (case)
        {"category": "PRJ", "value": "Pelican"}]})
    assert r.json() == {"added": 2, "skipped": 1}
    upload(client, pid, "a.txt", "Le dossier Pelican avance avec Logidis.".encode())
    process(client, pid)
    out = next(iter(export_files(client, pid, export(client, pid)["id"]).values()))
    assert "Logidis" not in out and "Pelican" not in out
    terms = client.get(f"/api/v1/projects/{pid}/dictionary").json()
    assert {t["source"] for t in terms} == {"crm-export"}


def test_manual_merge_survives_new_imports(client, project):
    pid, _ = _setup(client, project)
    entities = client.get(f"/api/v1/projects/{pid}/entities", params={"category": "PER"}).json()
    partial = next(e for e in entities if e["value"] == "Dupont")
    full = next(e for e in entities if e["value"] == "Jean Dupont")
    client.post(f"/api/v1/projects/{pid}/entities/{partial['id']}/merge", json={"target_id": full["id"]})
    upload(client, pid, "suite.txt", "Relance : M. Dupont attend la réponse.".encode())
    process(client, pid)
    files = export_files(client, pid, export(client, pid)["id"])
    suite = next(v for k, v in files.items() if "suite" in k)
    assert f"M. {full['pseudonym']}" in suite  # the person's decision is reused, not re-asked
