"""Key rotation: master key (two-phase, crash-safe) and project data key."""

import pytest
from fastapi.testclient import TestClient
from helpers import export, export_files, process, upload
from sqlalchemy import LargeBinary

from datacool.config import KeySource, Settings
from datacool.db import Base
from datacool.security import crypto
from datacool.vault import keys_cli, master_key
from datacool.vault.rotation import FIELDS, NOT_PROJECT_DATA

V1 = "/api/v1"
H = {"X-Datacool-Request": "1"}


def test_every_encrypted_column_is_covered_by_rotation():
    """A new encrypted column must be added to the rotation registry."""
    from datacool import models  # noqa: F401

    encrypted = {(t.name, c.name) for t in Base.metadata.tables.values() for c in t.columns
                 if isinstance(c.type, LargeBinary)}
    covered = {(f.model.__tablename__, f.column) for f in FIELDS} | NOT_PROJECT_DATA
    assert encrypted - covered == set()


@pytest.fixture
def file_settings(tmp_path):
    key_file = tmp_path / "master_key"
    key_file.write_text(crypto.new_key().hex())
    key_file.chmod(0o600)
    return Settings(data_dir=tmp_path / "data", key_source=KeySource.FILE, master_key_file=key_file)


def _app(settings):
    from datacool.main import create_app

    return TestClient(create_app(settings), base_url="http://127.0.0.1:8765", headers=H)


def _populate(c):
    pid = c.post(f"{V1}/projects", json={"name": "Dossier Kestrel"}, headers={"Idempotency-Key": "k-" + "a" * 10}).json()["id"]
    upload(c, pid, "a.txt", "Réunion avec Jean Dupont, IBAN FR7630006000011234567890189.".encode())
    process(c, pid)
    exp = export(c, pid)
    token = next(e["pseudonym"] for e in c.get(f"{V1}/projects/{pid}/entities").json() if e["value"] == "Jean Dupont")
    return pid, exp, token


def _still_readable(settings, pid, exp, token):
    with _app(settings) as c:
        assert c.get(f"{V1}/projects/{pid}").json()["name"] == "Dossier Kestrel"
        assert any(e["value"] == "Jean Dupont" for e in c.get(f"{V1}/projects/{pid}/entities").json())
        r = c.post(f"{V1}/projects/{pid}/restore", json={"text": f"Voir {token}.", "export_id": exp["id"]})
        assert r.json()["text"] == "Voir Jean Dupont."
        assert "Jean Dupont" not in "".join(export_files(c, pid, exp["id"]).values())
        replay = c.post(f"{V1}/projects", json={"name": "Dossier Kestrel"}, headers={"Idempotency-Key": "k-" + "a" * 10})
        assert replay.json()["id"] == pid  # idempotency responses re-encrypted too


def test_master_key_rotation(file_settings):
    with _app(file_settings) as c:
        pid, exp, token = _populate(c)
    old = file_settings.master_key_file.read_text()
    counts = keys_cli.rotate_master_key(file_settings)
    assert counts["project_keys"] == 2 and counts["projects"] == 1 and counts["idempotency"] >= 1
    assert file_settings.master_key_file.read_text() != old
    assert not file_settings.master_key_file.with_name("master_key.next").exists()
    assert list(file_settings.data_dir.glob("*.avant-rotation-cle-maitresse-*"))  # backup before
    _still_readable(file_settings, pid, exp, token)
    file_settings.master_key_file.write_text(old)  # the old key no longer opens anything
    with pytest.raises(master_key.MasterKeyError):
        _app(file_settings).__enter__()


def test_interrupted_master_rotation_recovers_at_startup(file_settings):
    from datacool.db import session_factory
    from datacool.vault.rotation import rotate_master

    with _app(file_settings) as c:
        pid, exp, token = _populate(c)
    old, new = bytes.fromhex(file_settings.master_key_file.read_text()), crypto.new_key()
    master_key.store_next(file_settings, new)
    with session_factory()() as s:  # crash after the database changed, before the key was promoted
        rotate_master(s, old, new)
        s.commit()
    _still_readable(file_settings, pid, exp, token)
    assert file_settings.master_key_file.read_text() == new.hex()


def test_project_data_key_rotation(file_settings):
    from datacool.db import session_factory
    from datacool.vault.models import ProjectKey

    with _app(file_settings) as c:
        pid, exp, token = _populate(c)
    before = {p.name for p in (file_settings.blob_dir / pid).iterdir()}
    counts = keys_cli.rotate_project_key(file_settings, pid)
    assert counts["files"] == 3 and counts["entity"] >= 1 and counts["mapping"] >= 1
    after = {p.name for p in (file_settings.blob_dir / pid).iterdir()}
    assert len(after) == len(before) and not before & after  # all files rewritten, old ones deleted
    with session_factory()() as s:
        versions = sorted(k.key_version for k in s.query(ProjectKey).filter_by(project_id=pid, purpose="data"))
    assert versions == [2]
    _still_readable(file_settings, pid, exp, token)


def test_rotation_refused_with_an_environment_key(settings):
    with pytest.raises(master_key.MasterKeyError):
        master_key.store_next(settings, crypto.new_key())
