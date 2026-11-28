"""Backups: a consistent copy of the database and the encrypted files.

The archive never contains the master key: values and files inside are
already encrypted, and without the key the archive is unreadable. Keep the
key's own backup elsewhere. A manifest lists every member with its SHA-256;
``verify`` checks it, the database integrity, the audit chain, and that the
current master key can open each project's keys.
"""

import hashlib
import io
import json
import os
import shutil
import sqlite3
import tarfile
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from datacool.config import Settings

DB_NAME = "datacool.sqlite3"


class BackupError(RuntimeError):
    pass


def create(settings: Settings, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = destination / f"datacool-backup-{stamp}.tar"
    with tempfile.TemporaryDirectory(dir=settings.tmp_dir) as tmp:
        db_copy = Path(tmp) / DB_NAME
        with sqlite3.connect(settings.db_path) as src, sqlite3.connect(db_copy) as dst:
            src.backup(dst)  # consistent even while Datacool is running
        members = {DB_NAME: db_copy}
        for blob in sorted(settings.blob_dir.rglob("*.bin")):
            members[f"blobs/{blob.relative_to(settings.blob_dir)}"] = blob
        manifest = {"format": 1, "created_at": stamp, "revision": _revision(db_copy),
                    "files": {name: _sha256(path) for name, path in members.items()}}
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh, tarfile.open(fileobj=fh, mode="w") as tar:
            data = json.dumps(manifest, indent=2).encode()
            info = tarfile.TarInfo("manifest.json")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
            for name, path in members.items():
                tar.add(path, arcname=name)
    return target


def verify(settings: Settings, archive: Path, master_key: bytes | None = None) -> dict:
    with tempfile.TemporaryDirectory(dir=settings.tmp_dir) as tmp:
        root = _extract(archive, Path(tmp))
        manifest = json.loads((root / "manifest.json").read_text())
        for name, digest in manifest["files"].items():
            if _sha256(root / name) != digest:
                raise BackupError(f"altered_member:{name}")
        db = root / DB_NAME
        with sqlite3.connect(db) as conn:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise BackupError("database_corrupt")
        report = {"revision": manifest["revision"], "files": len(manifest["files"]), "audit_chain_intact": None,
                  "projects_readable": None}
        report.update(_deep_checks(db, master_key))
    return report


def restore(settings: Settings, archive: Path) -> None:
    """Into an empty data folder only: never overwrites a live database."""
    if settings.db_path.exists():
        raise BackupError("data_dir_not_empty")
    verify(settings, archive)
    with tempfile.TemporaryDirectory(dir=settings.tmp_dir) as tmp:
        root = _extract(archive, Path(tmp))
        settings.blob_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        shutil.copy2(root / DB_NAME, settings.db_path)
        for blob in (root / "blobs").rglob("*.bin") if (root / "blobs").exists() else []:
            target = settings.blob_dir / blob.relative_to(root / "blobs")
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            shutil.copy2(blob, target)


def _deep_checks(db: Path, master_key: bytes | None) -> dict:
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import Session

    from datacool.audit.service import verify_chain
    from datacool.projects.models import Project
    from datacool.security.crypto import DecryptionError
    from datacool.vault.service import Vault

    engine = create_engine(f"sqlite:///{db}")
    with Session(engine) as s:
        intact, _ = verify_chain(s)
        readable = None
        if master_key is not None:
            vault, readable = Vault(master_key), 0
            for project_id in s.scalars(select(Project.id)):
                try:
                    vault.project_keys(s, project_id)
                except DecryptionError as exc:
                    raise BackupError("master_key_mismatch") from exc
                readable += 1
    engine.dispose()
    return {"audit_chain_intact": intact, "projects_readable": readable}


def _extract(archive: Path, into: Path) -> Path:
    with tarfile.open(archive) as tar:
        tar.extractall(into, filter="data")  # no absolute paths, links or special files
    return into


def _revision(db: Path) -> str | None:
    with sqlite3.connect(db) as conn:
        row = conn.execute("SELECT version_num FROM alembic_version").fetchone()
    return row[0] if row else None


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
