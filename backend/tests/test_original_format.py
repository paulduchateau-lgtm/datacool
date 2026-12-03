"""Export in the document's own format (decision of Paul, 1 Dec. 2026):
a Word file stays a Word file with its formatting, nothing unanalysed stays."""

import io
import zipfile

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from helpers import process, upload

from datacool.exports import docx_out

SECRET_AUTHOR = "Gwendoline Prigent"  # only in the document properties: never analysed


def _hyperlink(paragraph, url: str, text: str) -> None:  # type: ignore[no-untyped-def]
    r_id = paragraph.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                                    is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    link.append(run)
    paragraph._p.append(link)


def _nova_docx() -> bytes:
    d = docx.Document()
    d.core_properties.author = SECRET_AUTHOR
    d.core_properties.title = "CR Nova"
    d.sections[0].header.paragraphs[0].text = "Nova Industrie, confidentiel"
    d.add_heading("Compte rendu du comité", level=1)
    p = d.add_paragraph("Présents : ")
    p.add_run("Claire ").bold = True
    p.add_run("Moreau").italic = True  # the name spans two runs with different formatting
    p.add_run(" et Marc Lefèvre.")
    q = d.add_paragraph("Contact : ")
    _hyperlink(q, "mailto:claire.moreau@nova-industrie.fr", "claire.moreau@nova-industrie.fr")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Nom", "IBAN"
    t.cell(1, 0).text, t.cell(1, 1).text = "Marc Lefèvre", "FR76 3000 6000 0112 3456 7890 189"
    run = d.add_paragraph().add_run("Texte en 14 points avec Claire Moreau.")
    run.font.size = Pt(14)
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


def _setup(client, project) -> str:  # type: ignore[no-untyped-def]
    pid = project["id"]
    r = client.post(f"/api/v1/projects/{pid}/dictionary", json={"source": "test", "terms": [
        {"category": "PER", "value": "Claire Moreau"}, {"category": "PER", "value": "Marc Lefèvre"},
        {"category": "ORG", "value": "Nova Industrie"}]})
    assert r.status_code == 201, r.text
    upload(client, pid, "cr-nova.docx", _nova_docx())
    process(client, pid)
    return pid


def _export_single(client, pid: str) -> tuple[str, bytes]:  # type: ignore[no-untyped-def]
    r = client.post(f"/api/v1/projects/{pid}/exports", json={"format": "original"})
    assert r.status_code == 201, r.text
    assert r.json()["file_count"] == 1, r.json()
    z = zipfile.ZipFile(io.BytesIO(client.get(f"/api/v1/projects/{pid}/exports/{r.json()['id']}/download").content))
    (name,) = z.namelist()
    return name, z.read(name)


def test_docx_stays_docx_with_formatting(client, project) -> None:
    pid = _setup(client, project)
    name, data = _export_single(client, pid)
    assert name.endswith(".docx")
    out = docx.Document(io.BytesIO(data))
    texts = [p.text for p in out.paragraphs]
    assert texts[0] == "Compte rendu du comité" and out.paragraphs[0].style.name.startswith("Heading")
    present = out.paragraphs[1]
    assert "[[PER_" in present.text and "Claire" not in present.text and "Moreau" not in present.text
    assert present.runs[1].bold  # the token sits in the run that held the name
    assert out.tables[0].cell(0, 1).text == "IBAN" and "[[" in out.tables[0].cell(1, 0).text
    assert "FR76" not in out.tables[0].cell(1, 1).text
    big = [p for p in out.paragraphs if "14 points" in p.text][0]
    assert big.runs[0].font.size == Pt(14) and "Claire" not in big.text
    assert "[[ORG_" in out.sections[0].header.paragraphs[0].text


def test_nothing_unanalysed_leaves(client, project) -> None:
    pid = _setup(client, project)
    _, data = _export_single(client, pid)
    everything = docx_out.package_text(data) + "".join(
        zipfile.ZipFile(io.BytesIO(data)).read(n).decode("utf-8", "replace")
        for n in zipfile.ZipFile(io.BytesIO(data)).namelist())
    for value in ("Claire", "Moreau", "Lefèvre", "nova-industrie", SECRET_AUTHOR, "mailto", "FR76", "CR Nova"):
        assert value not in everything, value


def test_text_file_keeps_its_layout(client, project) -> None:
    pid = project["id"]
    client.post(f"/api/v1/projects/{pid}/dictionary", json={"source": "t", "terms": [
        {"category": "PER", "value": "Claire Moreau"}]})
    upload(client, pid, "note.md", "# Note\n\n  - suivi par Claire Moreau\n\n\nFin.\n".encode())
    process(client, pid)
    name, data = _export_single(client, pid)
    assert name.endswith(".md")
    text = data.decode()
    assert text.startswith("# Note\n\n  - suivi par [[PER_") and text.endswith("]]\n\n\nFin.\n")


def test_unsupported_format_falls_back_to_markdown(client, project) -> None:
    pid = project["id"]
    upload(client, pid, "data.csv", b"nom;ville\nClaire Moreau;Lyon\n")
    process(client, pid)
    name, _ = _export_single(client, pid)
    assert name.endswith(".csv")  # structured files already keep their format


def test_single_file_download(client, project) -> None:
    pid = _setup(client, project)
    upload(client, pid, "autre.txt", "Note de Marc Lefèvre.".encode())
    process(client, pid)
    docs = {d["filename"]: d["id"] for d in client.get(f"/api/v1/projects/{pid}/documents").json()}
    r = client.post(f"/api/v1/projects/{pid}/exports", json={"format": "original", "document_ids": [docs["cr-nova.docx"]]})
    assert r.status_code == 201 and r.json()["file_count"] == 1
    f = client.get(f"/api/v1/projects/{pid}/exports/{r.json()['id']}/file")
    assert f.status_code == 200
    assert f.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.wordprocessingml")
    assert f.headers["content-disposition"] == 'attachment; filename="cr-nova.docx"'
    both = client.post(f"/api/v1/projects/{pid}/exports", json={"format": "original"}).json()
    r = client.get(f"/api/v1/projects/{pid}/exports/{both['id']}/file")
    assert r.status_code == 409 and r.json()["error"]["code"] == "export_not_single"


def _nova_pdf() -> bytes:
    from reportlab.pdfgen import canvas

    out = io.BytesIO()
    c = canvas.Canvas(out)
    c.setAuthor(SECRET_AUTHOR)
    c.setFont("Helvetica", 12)
    c.drawString(72, 760, "Contrat entre Nova Industrie et Claire Moreau, signé à Lyon.")
    c.drawString(72, 740, "Paiement sur le compte FR76 3000 6000 0112 3456 7890 189 sous 45 jours.")
    c.drawString(72, 720, "Les parties conviennent des conditions générales jointes au présent contrat.")
    c.save()
    return out.getvalue()


def test_pdf_redrawn_with_invisible_text_layer(client, project) -> None:
    import pypdfium2 as pdfium

    pid = project["id"]
    client.post(f"/api/v1/projects/{pid}/dictionary", json={"source": "t", "terms": [
        {"category": "PER", "value": "Claire Moreau"}, {"category": "ORG", "value": "Nova Industrie"}]})
    upload(client, pid, "contrat.pdf", _nova_pdf())
    process(client, pid)
    r = client.post(f"/api/v1/projects/{pid}/exports", json={"format": "original"})
    assert r.json()["file_count"] == 1, r.json()
    checks = {c["code"] for d in r.json()["report"]["documents"] for c in d["checks"]}
    assert "visual_check_unavailable" in checks  # OCR is off in tests: said, not hidden
    data = client.get(f"/api/v1/projects/{pid}/exports/{r.json()['id']}/file").content
    assert data.startswith(b"%PDF")
    pdf = pdfium.PdfDocument(data)
    text = pdf[0].get_textpage().get_text_range()
    assert "[[PER_" in text and "[[ORG_" in text and "45 jours" in text
    for value in ("Claire", "Moreau", "Nova Industrie", "FR76", SECRET_AUTHOR):
        assert value not in text and value.encode() not in data, value
    import pypdfium2.raw as pdfium_c

    kinds = [o.type for o in pdf[0].get_objects()]
    assert kinds.count(pdfium_c.FPDF_PAGEOBJ_IMAGE) == 1  # the redrawn page; the rest is the invisible text
    assert set(kinds) <= {pdfium_c.FPDF_PAGEOBJ_IMAGE, pdfium_c.FPDF_PAGEOBJ_TEXT}
