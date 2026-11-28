"""Backups: consistent, complete, verifiable, never containing the master key."""

import tarfile

import pytest
from helpers import process, upload

from datacool import backup
from datacool.config import KeySource, Settings
from datacool.security import crypto

V1 = "/api/v1"


def _with_data(client, project):
    upload(client, project["id"], "a.txt", "Réunion avec Jean Dupont.".encode())
    process(client, project["id"])


def test_backup_is_verified_and_never_contains_the_master_key(client, project, settings, tmp_path):
    _with_data(client, project)
    archive = backup.create(settings, tmp_path / "backups")
    assert oct(archive.stat().st_mode & 0o777) == "0o600"
    report = backup.verify(settings, archive, bytes.fromhex(settings.master_key_hex))
    assert report["audit_chain_intact"] is True and report["projects_readable"] == 1
    assert report["revision"] and report["files"] >= 3  # database + original + extraction
    raw = archive.read_bytes()
    assert bytes.fromhex(settings.master_key_hex) not in raw and settings.master_key_hex.encode() not in raw
    assert b"Jean Dupont" not in raw  # values and files stay encrypted inside
    with pytest.raises(backup.BackupError, match="master_key_mismatch"):
        backup.verify(settings, archive, crypto.new_key())


def test_altered_archive_is_refused(client, project, settings, tmp_path):
    _with_data(client, project)
    archive = backup.create(settings, tmp_path / "b")
    altered = tmp_path / "altered.tar"
    with tarfile.open(archive) as src, tarfile.open(altered, "w") as dst:
        for m in src.getmembers():
            data = src.extractfile(m).read()
            if m.name.startswith("blobs/"):
                data = data[:-1] + bytes([data[-1] ^ 1])
            dst.addfile(m, fileobj=__import__("io").BytesIO(data))
    with pytest.raises(backup.BackupError, match="altered_member"):
        backup.verify(settings, altered)


def test_restore_into_an_empty_folder_only(client, project, settings, tmp_path):
    _with_data(client, project)
    archive = backup.create(settings, tmp_path / "b")
    with pytest.raises(backup.BackupError, match="data_dir_not_empty"):
        backup.restore(settings, archive)
    fresh = Settings(mode=settings.mode, data_dir=tmp_path / "restored", key_source=KeySource.ENV,
                     allow_env_key=True, master_key_hex=settings.master_key_hex)
    fresh.tmp_dir.mkdir(parents=True)
    backup.restore(fresh, archive)
    from fastapi.testclient import TestClient

    from datacool.main import create_app

    with TestClient(create_app(fresh), base_url="http://127.0.0.1:8765") as c:
        projects = c.get(f"{V1}/projects").json()
        assert [p["name"] for p in projects] == [project["name"]]
        assert any(e["value"] == "Jean Dupont" for e in c.get(f"{V1}/projects/{project['id']}/entities").json())
