"""The whole fictional Nova Industrie corpus, with local OCR."""

import pytest

pytest.importorskip("reportlab")

from helpers import export, export_files, process, upload  # noqa: E402,F401

from datacool.demo.data import ORGS, PEOPLE  # noqa: E402
from datacool.demo.generate import FILES, generate  # noqa: E402
from datacool.ocr import engine  # noqa: E402


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    out = tmp_path_factory.mktemp("nova")
    generate(out)
    return out


@pytest.fixture
def ocr(monkeypatch):
    monkeypatch.delenv("DATACOOL_OCR_ENGINE", raising=False)
    engine.get_engine.cache_clear()
    if engine.get_engine() is None:
        pytest.skip("aucun moteur OCR local (Apple Vision ou Tesseract)")


def _issues_by_doc(client, pid):
    docs = {d["id"]: d["filename"] for d in client.get(f"/api/v1/projects/{pid}/documents").json()}
    out: dict[str, set[str]] = {}
    for i in client.get(f"/api/v1/projects/{pid}/issues").json():
        out.setdefault(docs[i["document_id"]], set()).add(i["code"])
    return out


def test_nova_corpus_end_to_end(client, project, corpus, ocr):
    pid = project["id"]
    for name, _ in FILES:
        upload(client, pid, name, (corpus / name).read_bytes())
    summary = process(client, pid)
    issues = _issues_by_doc(client, pid)
    # Every file of the corpus is processed (structured formats since phase 4).
    assert summary["documents"]["exception"] == 0, issues
    assert summary["documents"]["ready"] == 9
    # Removed elements are reported in the summary.
    assert "metadata_removed" in summary["notes"]
    assert "images_excluded" in summary["notes"]
    assert "hidden_content_removed" in summary["notes"]  # hidden sheet of the CRM export
    assert "formula_injection_neutralised" in summary["notes"]
    # "M. Dupont" could be Jean or Marc: never merged, flagged.
    assert summary["identities"]["ambiguous"] >= 1
    assert "identity_ambiguous" in issues["02_CR_comite_12_mars.docx"]

    exp = export(client, pid)
    assert exp["file_count"] == 9, exp["report"]
    files = export_files_raw(client, pid, exp["id"])
    text = "\n".join(_readable(name, data) for name, data in files.items())
    assert "sk_live" not in text and "Notes_internes" not in text and "Départ envisagé" not in text
    csv_out = next(_readable(n, d) for n, d in files.items() if n.endswith(".csv"))
    assert "'=HYPERLINK" in csv_out  # neutralised, never a live formula
    for person in PEOPLE.values():
        assert person["name"] not in text, person["name"]
        assert person["email"] not in text
    for org in ORGS.values():
        assert org["name"] not in text
        if "iban" in org:
            assert org["iban"] not in text and org["siren"] not in text
    # Scanned lease (no text layer): its content was read by OCR and transformed.
    scan = next(_readable(n, d) for n, d in files.items() if "BAIL" in _readable(n, d).upper())
    assert "[[ORG_" in scan and "Transports Lestrac" not in scan


def test_without_ocr_a_scanned_page_blocks_the_document(client, project, corpus):
    pid = project["id"]
    upload(client, pid, "06_Scan_bail_commercial.pdf", (corpus / "06_Scan_bail_commercial.pdf").read_bytes())
    upload(client, pid, "01_Contrat_fourniture.pdf", (corpus / "01_Contrat_fourniture.pdf").read_bytes())
    summary = process(client, pid)
    assert summary["documents"] == {**summary["documents"], "ready": 1, "exception": 1}
    issue = next(i for i in client.get(f"/api/v1/projects/{pid}/issues").json() if i["code"] == "page_not_processed")
    assert "exclude_document" in issue["actions"]
    # Ready files export without waiting for the exception.
    assert export(client, pid)["file_count"] == 1
    r = client.post(f"/api/v1/projects/{pid}/issues/{issue['id']}/resolve", json={"action": "exclude_document"})
    assert r.status_code == 204
    assert client.get(f"/api/v1/projects/{pid}/summary").json()["documents"]["excluded"] == 1


def _mixed_pdf() -> bytes:
    """Page 1: native text. Page 2: the same kind of content as a picture only."""
    import io

    from PIL import Image, ImageDraw
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    from datacool.demo.visual import _font

    img = Image.new("RGB", (1600, 400), "white")
    ImageDraw.Draw(img).text((60, 150), "Visa de Hugo Faure pour Transports Lestrac", fill="black", font=_font(56)[0])
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.drawString(72, 760, "Page native : contrat signé par Sophie Morel pour Atelier Berthier SAS.")
    c.showPage()
    c.drawImage(ImageReader(img), 40, 500, width=520, height=130)
    c.showPage()
    c.save()
    return buf.getvalue()


def test_mixed_pdf_native_and_scanned_pages(client, project, ocr):
    pid = project["id"]
    upload(client, pid, "mixte.pdf", _mixed_pdf())
    summary = process(client, pid)
    assert summary["documents"]["ready"] == 1, client.get(f"/api/v1/projects/{pid}/issues").json()
    values = {e["value"] for e in client.get(f"/api/v1/projects/{pid}/entities").json()}
    assert "Sophie Morel" in values  # native text layer
    assert "Hugo Faure" in values  # page read by OCR
    out = next(iter(export_files(client, pid, export(client, pid)["id"]).values()))
    assert "Hugo Faure" not in out and "Sophie Morel" not in out


def export_files_raw(client, pid, export_id):
    import io
    import zipfile

    r = client.get(f"/api/v1/projects/{pid}/exports/{export_id}/download")
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        return {n: zf.read(n) for n in zf.namelist()}


def _readable(name, data):
    if name.endswith(".xlsx"):
        import io

        import openpyxl

        wb = openpyxl.load_workbook(io.BytesIO(data))
        return "\n".join(str(v) for ws in wb.worksheets for row in ws.iter_rows(values_only=True) for v in row)
    return data.decode()
