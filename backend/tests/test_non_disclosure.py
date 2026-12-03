"""Non-disclosure (spec, security tests): no known original value of the
fictional corpus ends up in an export, with the real detection engine.

Values the default policy keeps on purpose (places, dates) and amounts
(turned into ranges) are not listed."""

import io
import zipfile

import openpyxl
import pytest
from helpers import export, process, upload

pytest.importorskip("reportlab")

from datacool.demo.data import CONTRACT_REF, CUSTOMERS, ORGS, PEOPLE, PROJECT  # noqa: E402
from datacool.demo.generate import FILES, generate  # noqa: E402
from datacool.demo.hr import STAFF  # noqa: E402
from test_ner import MODELS, needs_model  # noqa: E402
from test_nova_corpus import ocr  # noqa: E402,F401  (fixture: local OCR on)

V1 = "/api/v1"


def known_values() -> set[str]:
    values = {CONTRACT_REF, PROJECT["name"], "Horizon"}
    for p in PEOPLE.values():
        values |= {p["name"], p["email"], p["tel"], p["name"].split()[-1]} | ({p["matricule"]} if p["matricule"] else set())
    for o in ORGS.values():
        values |= {o["name"], *(v for v in o["variants"] if v != "la Société")}
        values |= {o[k] for k in ("siren", "iban") if k in o}
    for cid, org, contact in CUSTOMERS:
        values |= {cid, org, contact}
    for m, nom, prenom, *_ in STAFF:
        values |= {m, f"{prenom} {nom}"}
    return {v for v in values if len(v) >= 4}


def _texts(name: str, data: bytes) -> str:
    if name.endswith(".xlsx"):
        wb = openpyxl.load_workbook(io.BytesIO(data))
        cells = [str(v) for ws in wb.worksheets for row in ws.iter_rows(values_only=True) for v in row if v is not None]
        props = wb.properties
        return "\n".join(cells + [str(props.creator), str(props.lastModifiedBy), str(props.title)])
    if name.endswith(".docx"):  # every text and attribute of every XML part
        from datacool.exports.docx_out import package_text

        return package_text(data)
    if name.endswith((".pdf", ".png", ".jpg")):  # the text layer, and what OCR reads in the pixels
        return _visible(name, data)
    return data.decode()


def _visible(name: str, data: bytes) -> str:
    from PIL import Image

    from datacool.ocr import get_engine

    images, text = [], ""
    if name.endswith(".pdf"):
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(data)
        text = "\n".join(page.get_textpage().get_text_range() for page in pdf)
        images = [page.render(scale=2).to_pil() for page in pdf]
    else:
        images = [Image.open(io.BytesIO(data))]
    engine = get_engine()
    assert engine is not None, "OCR needed to read the redrawn pages"
    return text + "\n" + "\n".join(line.text for image in images for line in engine.recognize(image, ("fr",)))


@pytest.mark.real_ner
@needs_model
@pytest.mark.parametrize("fmt", ["md", "original"])
def test_no_known_value_leaves_in_an_export(client, project, settings, tmp_path, monkeypatch, ocr, fmt):
    monkeypatch.setattr(settings, "models_dir", MODELS)
    corpus = tmp_path / "nova"
    generate(corpus)
    pid = project["id"]
    for name, _ in FILES:
        upload(client, pid, name, (corpus / name).read_bytes())
    process(client, pid)
    exp = export(client, pid, format=fmt)
    assert exp["file_count"] == len(FILES), exp["report"]
    r = client.get(f"{V1}/projects/{pid}/exports/{exp['id']}/download")
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        exported = {n: _texts(n, zf.read(n)) for n in zf.namelist()}
    leaks = sorted({(v, n) for v in known_values() for n, text in exported.items() if v.casefold() in text.casefold()})
    names = " ".join(exported)
    leaks += [(v, "nom de fichier") for v in known_values() if v.casefold() in names.casefold()]
    assert leaks == [], leaks
