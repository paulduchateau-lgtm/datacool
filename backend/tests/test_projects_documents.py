import io
import zipfile

PDF = b"%PDF-1.4\n% Contrat de cession, Jean Dupont, Aquitaine Industrie\n%%EOF"
MARKER = b"Aquitaine Industrie"


def _files_bytes(settings) -> bytes:
    """Everything Datacool wrote on disk: database (+WAL) and encrypted blobs."""
    out = b""
    for path in settings.data_dir.rglob("*"):
        if path.is_file():
            out += path.read_bytes()
    return out


def test_create_and_list_project(client, project):
    assert project["name"] == "Cession site de Lyon"
    listed = client.get("/api/v1/projects").json()
    assert [p["id"] for p in listed] == [project["id"]]
    assert project["default_policy_id"]


def test_project_metadata_not_stored_in_clear(client, project, settings):
    disk = _files_bytes(settings)
    assert b"Cession site de Lyon" not in disk
    assert b"Due diligence Nova" not in disk


def test_upload_stores_document_encrypted(client, project, settings):
    r = client.post(f"/api/v1/projects/{project['id']}/documents",
                    files={"file": ("Protocole_cession_Dupont.pdf", PDF, "application/pdf")})
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["mime_type"] == "application/pdf" and doc["status"] == "imported"
    assert doc["filename"] == "Protocole_cession_Dupont.pdf"
    disk = _files_bytes(settings)
    assert MARKER not in disk
    assert b"Protocole_cession_Dupont" not in disk


def test_mime_comes_from_content_not_client(client, project):
    r = client.post(f"/api/v1/projects/{project['id']}/documents",
                    files={"file": ("rapport.pdf", b"MZ\x90\x00 not a pdf \x00", "application/pdf")})
    assert r.json()["status"] == "rejected"
    assert r.json()["rejection_reason"] == "unsupported_format"


def test_fake_office_and_zip_bomb_are_rejected(client, project):
    fake = io.BytesIO()
    with zipfile.ZipFile(fake, "w") as zf:
        zf.writestr("payload.txt", "x")
    r = client.post(f"/api/v1/projects/{project['id']}/documents", files={"file": ("a.docx", fake.getvalue())})
    assert r.json()["rejection_reason"] == "unsupported_archive"

    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<x/>")
        zf.writestr("word/document.xml", "0" * 50_000_000)
    r = client.post(f"/api/v1/projects/{project['id']}/documents", files={"file": ("b.docx", bomb.getvalue())})
    assert r.json()["rejection_reason"] == "archive_bomb_suspected"


def test_duplicate_detection_within_project(client, project):
    url = f"/api/v1/projects/{project['id']}/documents"
    first = client.post(url, files={"file": ("a.pdf", PDF)}).json()
    client.post(url, files={"file": ("copie.pdf", PDF)})
    docs = client.get(url).json()
    assert docs[1]["duplicate_of"] == first["id"]


def test_projects_are_isolated(client):
    a = client.post("/api/v1/projects", json={"name": "A"}).json()
    b = client.post("/api/v1/projects", json={"name": "B"}).json()
    client.post(f"/api/v1/projects/{a['id']}/documents", files={"file": ("x.pdf", PDF)})
    client.post(f"/api/v1/projects/{b['id']}/documents", files={"file": ("x.pdf", PDF)})
    from datacool.db import session_factory
    from datacool.documents.models import Document

    with session_factory()() as s:
        digests = {d.project_id: d.content_digest for d in s.query(Document)}
    # Same file, different projects: digests differ because lookup keys differ.
    assert digests[a["id"]] != digests[b["id"]]
    assert client.get(f"/api/v1/projects/{a['id']}/documents").json()[0]["filename"] == "x.pdf"


def test_delete_project_shreds_files(client, project, settings):
    client.post(f"/api/v1/projects/{project['id']}/documents", files={"file": ("a.pdf", PDF)})
    assert any((settings.blob_dir / project["id"]).iterdir())
    assert client.delete(f"/api/v1/projects/{project['id']}").status_code == 204
    assert not (settings.blob_dir / project["id"]).exists()
    assert client.get(f"/api/v1/projects/{project['id']}").status_code == 404


def test_upload_size_limit(client, project, settings):
    settings.max_upload_bytes = 10
    r = client.post(f"/api/v1/projects/{project['id']}/documents", files={"file": ("a.pdf", PDF)})
    assert r.status_code == 413
