"""Encrypted file storage for originals, extractions and temporary files.

Encrypting the database alone is not enough: every file written to disk goes
through this store. Files are AES-GCM encrypted with the project data key and
named by a random id, so neither content nor filename leaks on disk.
"""

import os
import secrets
from pathlib import Path

from datacool.security import crypto
from datacool.vault.service import ProjectKeys


class BlobStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def put(self, keys: ProjectKeys, data: bytes, *, kind: str) -> str:
        ref = secrets.token_hex(16)
        path = self._path(keys.project_id, ref)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        blob = crypto.encrypt(keys.data, data, _aad(keys.project_id, ref, kind))
        tmp = path.with_suffix(".part")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(blob)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        return ref

    def get(self, keys: ProjectKeys, ref: str, *, kind: str) -> bytes:
        return crypto.decrypt(keys.data, self._path(keys.project_id, ref).read_bytes(), _aad(keys.project_id, ref, kind))

    def delete(self, project_id: str, ref: str) -> None:
        self._path(project_id, ref).unlink(missing_ok=True)

    def delete_project(self, project_id: str) -> None:
        folder = self.root / project_id
        if folder.exists():
            for f in folder.iterdir():
                f.unlink()
            folder.rmdir()

    def _path(self, project_id: str, ref: str) -> Path:
        if not (ref.isalnum() and project_id.isalnum()):
            raise ValueError("Référence de fichier invalide.")
        return self.root / project_id / f"{ref}.bin"


def _aad(project_id: str, ref: str, kind: str) -> bytes:
    return f"blob:{project_id}:{ref}:{kind}".encode()
