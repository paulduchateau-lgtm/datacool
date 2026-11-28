import csv

import pytest

pytest.importorskip("reportlab")

from datacool.demo.generate import FILES, generate  # noqa: E402

EXPECTED_MIME = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".csv": "text/csv",
    ".png": "image/png",
    ".json": "application/json",
}


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    out = tmp_path_factory.mktemp("nova")
    generate(out)
    return out


def test_demo_corpus_imports_without_rejection(client, project, corpus):
    for name, _ in FILES:
        r = client.post(f"/api/v1/projects/{project['id']}/documents",
                        files={"file": (name, (corpus / name).read_bytes())})
        doc = r.json()
        assert doc["status"] == "imported", (name, doc)
        assert doc["mime_type"] == EXPECTED_MIME[name[name.rfind("."):]]


def test_demo_traps_are_present(corpus):
    from openpyxl import load_workbook

    wb = load_workbook(corpus / "03_Export_CRM.xlsx")
    assert wb["Notes_internes"].sheet_state == "hidden"
    assert wb["Clients"]["C2"].comment is not None

    crm_ids = {row[0].value for row in wb["Clients"].iter_rows(min_row=2)}
    with (corpus / "04_Factures_fournisseurs.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter=";"))
    assert {r["client_ref"] for r in rows} <= crm_ids  # shared identifiers
    assert any(r["libelle"].startswith("=") for r in rows)  # formula injection payload

    scan = (corpus / "06_Scan_bail_commercial.pdf").read_bytes()
    assert b"Moreau" not in scan  # image-only PDF: no text layer
