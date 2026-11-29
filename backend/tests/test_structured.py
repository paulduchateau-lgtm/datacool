"""Phase 4: Excel, CSV and JSON on the fictional Nova corpus."""

import csv
import io
import json
import re
import zipfile

import openpyxl
import pytest
from helpers import export, process, upload

pytest.importorskip("reportlab")

from datacool.demo.generate import generate  # noqa: E402

V1 = "/api/v1"
CRM, INVOICES, ERP, HR = ("03_Export_CRM.xlsx", "04_Factures_fournisseurs.csv", "08_Export_ERP_fournisseurs.json",
                          "09_Effectifs_site.xlsx")
TOKEN = re.compile(r"\[\[[A-Z]+_[0-9A-F]{6}\]\]")


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    out = tmp_path_factory.mktemp("nova")
    generate(out)
    return out


def _load(client, project, corpus, names):
    pid = project["id"]
    ids = {n: upload(client, pid, n, (corpus / n).read_bytes())["id"] for n in names}
    return pid, ids, process(client, pid)


def _files(client, pid):
    exp = export(client, pid)
    r = client.get(f"{V1}/projects/{pid}/exports/{exp['id']}/download")
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        raw = {n: zf.read(n) for n in zf.namelist()}
    return exp, _ByOriginal(raw)


class _ByOriginal(dict):
    """Exported names are "NN_<original stem>.<ext>": look them up by original name."""

    def __getitem__(self, original):  # type: ignore[no-untyped-def]
        stem = original.split("_", 1)[1].rsplit(".", 1)[0] if original[:2].isdigit() else original.rsplit(".", 1)[0]
        return next(v for k, v in self.items() if stem in k)


def _rows_xlsx(data):
    wb = openpyxl.load_workbook(io.BytesIO(data))
    return wb, [list(r) for r in wb.active.iter_rows(values_only=True)]


def _rows_csv(data):
    return list(csv.reader(io.StringIO(data.decode()), delimiter=";"))


def test_joins_survive_across_three_files(client, project, corpus):
    pid, _, summary = _load(client, project, corpus, [CRM, INVOICES, ERP])
    assert summary["documents"]["ready"] == 3
    exp, files = _files(client, pid)
    assert exp["validation_status"] == "passed"
    wb, crm = _rows_xlsx(files[CRM])
    invoices, erp = _rows_csv(files[INVOICES]), json.loads(files[ERP])
    crm_ids = [r[0] for r in crm[1:]]
    assert all(TOKEN.fullmatch(i) for i in crm_ids)
    assert [r[1] for r in invoices[1:]] == crm_ids[:3]  # client_ref = customer_id, same tokens
    assert {s["vendor_id"] for s in erp["suppliers"]} == {crm_ids[0], crm_ids[1]}
    assert invoices[1][2] == invoices[2][2] == erp["suppliers"][0]["name"]  # Métallerie / Metallerie / MÉTALLERIE … SARL
    # Clean rebuild: visible sheet only, no comment, no author; formula neutralised; secret deleted.
    assert wb.sheetnames == ["Clients"] and wb.properties.creator == "Datacool"
    assert all(c.comment is None for row in wb.active.iter_rows() for c in row)
    assert invoices[3][6].startswith("'=")
    assert erp["api_key"] == "[supprimé]" and "sk_live" not in files[ERP].decode()
    assert erp["generated"] == "2026-03-14"  # structure, keys, order and kept values preserved


def test_homonyms_are_separated_by_their_employee_number(client, project, corpus):
    pid, _, summary = _load(client, project, corpus, [HR])
    _, files = _files(client, pid)
    wb, rows = _rows_xlsx(files[HR])
    header, data = rows[0], rows[1:]
    assert "Notes RH" not in header  # hidden column never exported
    first_jean, other_jean = data[0], data[8]
    assert first_jean[1] == first_jean[2]  # Nom and Prénom: one person, one token
    assert first_jean[1] != other_jean[1]  # two Jean Dupont, two employee numbers → two people
    assert data[1][7] == data[2][7]  # "J. Dupont" twice → one distinct token…
    assert data[1][7] not in (first_jean[1], other_jean[1])  # …never attached to either Jean automatically
    assert summary["identities"]["ambiguous"] >= 1
    assert all(str(s).startswith("[montant") for s in [r[5] for r in data])


def _column(client, pid, doc_id, header):
    return next(c for c in client.get(f"{V1}/projects/{pid}/documents/{doc_id}/columns").json() if c["header"] == header)


def test_fake_values_shared_by_a_join_group_and_restored(client, project, corpus):
    pid, ids, _ = _load(client, project, corpus, [CRM, INVOICES])
    suggestions = client.get(f"{V1}/projects/{pid}/column-groups/suggestions").json()
    join = next(g for g in suggestions if {m["header"] for m in g["members"]} == {"customer_id", "client_ref"})
    members = [{"document_id": m["document_id"], "column_id": m["column_id"]} for m in join["members"]]
    r = client.post(f"{V1}/projects/{pid}/column-groups", json={"members": members, "category": "REF",
                                                               "transformation": "fake"})
    assert r.status_code == 201 and r.json()["documents_to_process"] == 2
    process(client, pid)
    exp, files = _files(client, pid)
    assert exp["validation_status"] == "passed"  # fake values are not taken for leaks
    crm_ids = [r[0] for r in _rows_xlsx(files[CRM])[1][1:]]
    invoice_refs = [r[1] for r in _rows_csv(files[INVOICES])[1:]]
    assert all(re.fullmatch(r"CLI-\d{4}", i) and i not in ("CLI-1001", "CLI-1002", "CLI-1003") for i in crm_ids)
    assert invoice_refs == crm_ids[:3]  # same fake value in both files: the join still works
    answer = io.BytesIO(f"client;avis\n{crm_ids[0]};prioritaire\n".encode())
    r = client.post(f"{V1}/projects/{pid}/restore/file", data={"export_id": exp["id"]},
                    files={"file": ("reponse.csv", answer.getvalue())})
    assert r.status_code == 200 and "CLI-1001;prioritaire" in r.content.decode()


def test_numeric_and_date_rules_keep_types(client, project, corpus):
    pid, ids, _ = _load(client, project, corpus, [HR])
    doc = ids[HR]
    salary, entry = _column(client, pid, doc, "Salaire brut"), _column(client, pid, doc, "Entrée")
    assert salary["impact"]
    r = client.put(f"{V1}/projects/{pid}/documents/{doc}/columns/{salary['column_id']}",
                   json={"category": "MNT", "transformation": "round", "params": {"step": 5000}})
    assert r.json() == {"documents_to_process": 1}
    client.put(f"{V1}/projects/{pid}/documents/{doc}/columns/{entry['column_id']}",
               json={"category": "DATE", "transformation": "generalize", "params": {"granularity": "year"}})
    process(client, pid)
    _, files = _files(client, pid)
    rows = _rows_xlsx(files[HR])[1][1:]
    assert [r[5] for r in rows][:3] == [100000, 40000, 65000]  # numbers stay numbers, rounded
    assert [r[6] for r in rows][:2] == ["2014", "2019"]


def test_invalid_column_rules_are_refused(client, project, corpus):
    pid, ids, _ = _load(client, project, corpus, [HR])
    doc = ids[HR]
    email = _column(client, pid, doc, "Email")
    for body, reason in (({"category": "MAIL", "transformation": "round"}, "numeric_transformation_on_text"),
                         ({"category": "MAIL", "transformation": "range"}, "numeric_transformation_on_text"),
                         ({"category": None, "transformation": "token"}, "token_needs_category")):
        r = client.put(f"{V1}/projects/{pid}/documents/{doc}/columns/{email['column_id']}", json=body)
        assert r.status_code == 422 and r.json()["error"]["details"]["reason"] == reason


def test_project_scope_applies_to_other_files(client, project, corpus):
    pid, ids, _ = _load(client, project, corpus, [CRM])
    email = _column(client, pid, ids[CRM], "email")
    client.put(f"{V1}/projects/{pid}/documents/{ids[CRM]}/columns/{email['column_id']}",
               json={"category": "MAIL", "transformation": "fake", "scope": "project"})
    other = upload(client, pid, "contacts.csv", "nom;email\nPaul Garnier;paul.garnier@client2.example\n".encode())
    process(client, pid)
    assert _column(client, pid, other["id"], "email")["scope"] == "project"
    _, files = _files(client, pid)
    out = files["contacts.csv"].decode()
    assert "paul.garnier@client2.example" not in out and ".example" in out


def test_json_answer_is_restored_with_its_structure(client, project, corpus):
    pid, _, _ = _load(client, project, corpus, [ERP])
    exp, files = _files(client, pid)
    supplier = json.loads(files[ERP])["suppliers"][1]
    answer = json.dumps({"fournisseur": supplier["vendor_id"], "score": 7}).encode()
    r = client.post(f"{V1}/projects/{pid}/restore/file", data={"export_id": exp["id"]},
                    files={"file": ("avis.json", answer)})
    assert json.loads(r.content) == {"fournisseur": "CLI-1001", "score": 7}


def test_a_json_key_that_is_a_name_blocks_the_file(client, project):
    pid = project["id"]
    upload(client, pid, "a.json", json.dumps({"Jean Dupont": {"age": 41}}).encode())
    summary = process(client, pid)
    assert summary["documents"]["exception"] == 1
    assert client.get(f"{V1}/projects/{pid}/issues").json()[0]["code"] == "sensitive_json_keys"


def test_a_person_from_two_columns_is_protected_in_free_text_elsewhere(client, project):
    """"Pierre Sauvage" exists only as prénom + nom columns; another row's
    comment mentions "pierre sauvage". The export control knows the composite
    name, so detection must protect it too, instead of blocking the file."""
    pid = project["id"]
    rows = "client_id;nom;prenom;commentaire\nCLI-1;Sauvage;Pierre;Dossier complet.\n" \
           "CLI-2;Martin;Claire;Retrouver pierre sauvage au dépôt.\n"
    upload(client, pid, "clients.csv", rows.encode())
    assert process(client, pid)["documents"]["exception"] == 0
    exp, files = _files(client, pid)
    assert exp["file_count"] == 1
    text = files["clients.csv"].decode().casefold()
    assert "sauvage" not in text and "pierre" not in text
