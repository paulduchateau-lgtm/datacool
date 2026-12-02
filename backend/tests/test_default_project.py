"""Default project "Mes documents": documents can be dropped without creating
a project first (decision of Paul, 1 Dec. 2026)."""


def test_created_once_then_returned(client) -> None:
    r = client.post("/api/v1/projects/default", json={"name": "Mes documents"})
    assert r.status_code == 201, r.text
    first = r.json()
    assert first["is_default"] is True and first["name"] == "Mes documents"
    r = client.post("/api/v1/projects/default", json={"name": "My documents"})
    assert r.status_code == 200
    assert r.json()["id"] == first["id"] and r.json()["name"] == "Mes documents"


def test_other_projects_are_not_default(client, project) -> None:
    assert project["is_default"] is False
    client.post("/api/v1/projects/default", json={"name": "Mes documents"})
    flags = {p["name"]: p["is_default"] for p in client.get("/api/v1/projects").json()}
    assert flags == {"Mes documents": True, "Cession site de Lyon": False}


def test_deleted_default_is_recreated(client) -> None:
    first = client.post("/api/v1/projects/default", json={"name": "Mes documents"}).json()["id"]
    assert client.delete(f"/api/v1/projects/{first}").status_code == 204
    r = client.post("/api/v1/projects/default", json={"name": "Mes documents"})
    assert r.status_code == 201 and r.json()["id"] != first


def test_documents_go_straight_in(client) -> None:
    pid = client.post("/api/v1/projects/default", json={"name": "Mes documents"}).json()["id"]
    r = client.post(f"/api/v1/projects/{pid}/documents",
                    files={"file": ("note.txt", "Réunion avec Claire Moreau.".encode(), "text/plain")})
    assert r.status_code == 201, r.text
