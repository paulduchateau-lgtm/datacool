import io
import re

import docx
from helpers import export, export_files, process, upload

from datacool.exports import control
from datacool.exports.render import RenderedDocument

TEXT = "Réunion avec Jean Dupont le 12 mars 2026. IBAN FR7630006000011234567890189.\n"


def test_control_blocks_known_values_and_validated_identifiers():
    rules = {"PER": {"transformation": "token"}, "REF": {"transformation": "token"}}
    out = "[[PER_ABC123]] a vu Jean Dupont. IBAN FR7630006000011234567890189."
    issues = control.check(out, {("PER", "Jean Dupont")}, set(), rules, set())
    codes = {(c, s) for c, s, _ in issues}
    assert ("known_value_in_output", "blocking") in codes
    assert ("residual_identifier", "blocking") in codes
    clean = control.check("[[PER_ABC123]] a signé. [montant : entre 1 k€ et 10 k€]",
                          {("PER", "Jean Dupont")}, set(), rules, set())
    assert not [i for i in clean if i[1] == "blocking"]


def test_blocked_document_goes_to_exception_others_export(client, project, monkeypatch):
    pid = project["id"]
    upload(client, pid, "a.txt", b"Note de Claire Moreau.")
    upload(client, pid, "b.txt", TEXT.encode())
    process(client, pid)
    from datacool.exports import service

    real = service.render_document

    def leaky(session, doc, nd, rules, shift, **kw):  # simulate a transformation bug on one file
        rendered = real(session, doc, nd, rules, shift, **kw)
        if "IBAN" in nd.fragments[0].text:
            return RenderedDocument(texts=[f.text for f in nd.fragments], protected=rendered.protected)
        return rendered

    monkeypatch.setattr(service, "render_document", leaky)
    exp = export(client, pid)
    assert exp["validation_status"] == "partial" and exp["file_count"] == 1
    files = export_files(client, pid, exp["id"])
    assert "FR7630006000011234567890189" not in "".join(files.values())
    summary = client.get(f"/api/v1/projects/{pid}/summary").json()
    assert summary["documents"]["exception"] == 1


def test_cross_site_write_is_refused(client, project):
    pid = project["id"]
    r = client.delete(f"/api/v1/projects/{pid}", headers={"X-Datacool-Request": "", "Origin": "https://evil.example"})
    assert r.status_code == 403
    r = client.delete(f"/api/v1/projects/{pid}", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    r = client.post("/api/v1/projects", json={"name": "x"}, headers={"X-Datacool-Request": "0"})
    assert r.status_code == 403
    assert client.get(f"/api/v1/projects/{pid}").status_code == 200  # reads stay possible (CORS blocks foreign reads)


def test_export_to_folder_stays_under_export_root(client, project, settings):
    pid = project["id"]
    upload(client, pid, "a.txt", TEXT.encode())
    process(client, pid)
    exp = export(client, pid, destination="Nova")
    written = list((settings.export_root / "Nova").iterdir())
    assert len(written) == exp["file_count"] == 1
    assert "Jean Dupont" not in written[0].read_text()
    r = client.post(f"/api/v1/projects/{pid}/exports", json={"format": "md", "destination": ".."})
    assert r.status_code == 422


def test_date_shift_policy_and_restoration(client):
    r = client.post("/api/v1/projects", json={"name": "RH", "policy": "ressources-humaines"})
    pid = r.json()["id"]
    upload(client, pid, "a.txt", TEXT.encode())
    process(client, pid)
    exp = export(client, pid)
    out = next(iter(export_files(client, pid, exp["id"]).values()))
    assert "12 mars 2026" not in out
    shifted = re.search(r"le (\d{1,2} \w+ \d{4})", out).group(1)
    person = re.search(r"\[\[PER_[0-9A-F]{6}\]\]", out).group()
    body = client.post(f"/api/v1/projects/{pid}/restore",
                       json={"text": f"{person} est convoqué le {shifted}.", "export_id": exp["id"]}).json()
    assert body["text"] == "Jean Dupont est convoqué le 12 mars 2026."
    assert [i["code"] for i in body["issues"]] == ["date_unshifted"]


def test_docx_answer_is_restored(client, project):
    pid = project["id"]
    upload(client, pid, "a.txt", TEXT.encode())
    process(client, pid)
    exp = export(client, pid)
    person = re.search(r"\[\[PER_[0-9A-F]{6}\]\]", next(iter(export_files(client, pid, exp["id"]).values()))).group()
    d = docx.Document()
    d.add_paragraph(f"Synthèse : {person} doit relire le contrat.")
    buf = io.BytesIO()
    d.save(buf)
    r = client.post(f"/api/v1/projects/{pid}/restore/file", data={"export_id": exp["id"]},
                    files={"file": ("reponse.docx", buf.getvalue())})
    assert r.status_code == 200 and r.headers["x-datacool-replaced"] == "1"
    restored = docx.Document(io.BytesIO(r.content))
    assert restored.paragraphs[0].text == "Synthèse : Jean Dupont doit relire le contrat."


def test_audit_log_holds_no_document_values(client, project, settings):
    pid = project["id"]
    upload(client, pid, "Dossier Jean Dupont.txt", TEXT.encode())
    process(client, pid)
    exp = export(client, pid)
    client.post(f"/api/v1/projects/{pid}/restore", json={"text": "x", "export_id": exp["id"]})
    from datacool.audit.models import AuditEvent
    from datacool.db import session_factory

    with session_factory()() as s:
        dump = repr([(e.action, e.sanitized_metadata) for e in s.query(AuditEvent)])
    for value in ("Dupont", "FR763000", "12 mars", "Dossier"):
        assert value not in dump
    raw = b"".join(p.read_bytes() for p in settings.data_dir.rglob("*") if p.is_file())  # db, WAL, blobs
    assert b"Dupont" not in raw and b"FR7630006000011234567890189" not in raw
