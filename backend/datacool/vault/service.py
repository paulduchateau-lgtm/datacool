"""Key hierarchy and value encryption.

master key ──wraps──▶ project data key   (values, files)
           └─wraps──▶ project lookup key (HMAC digests)

Each ciphertext carries AAD "<project>:<kind>:<object>:<field>" so a value
moved to another row, field or project no longer decrypts.
"""

from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from datacool.security import crypto
from datacool.vault.models import ProjectKey

DATA, LOOKUP = "data", "lookup"


@dataclass(frozen=True)
class ProjectKeys:
    project_id: str
    data: bytes
    lookup: bytes


class Vault:
    def __init__(self, master_key: bytes) -> None:
        self._master = master_key

    # -- app-level metadata (project name...) ---------------------------------
    def seal_meta(self, value: str, *, project_id: str, field: str) -> bytes:
        return crypto.encrypt(self._master, value.encode(), _aad(project_id, "project", project_id, field))

    def open_meta(self, blob: bytes, *, project_id: str, field: str) -> str:
        return crypto.decrypt(self._master, blob, _aad(project_id, "project", project_id, field)).decode()

    # -- service records (idempotency...), not tied to a project -------------
    def seal_internal(self, data: bytes, *, kind: str, object_id: str) -> bytes:
        return crypto.encrypt(self._master, data, f"internal:{kind}:{object_id}".encode())

    def open_internal(self, blob: bytes, *, kind: str, object_id: str) -> bytes:
        return crypto.decrypt(self._master, blob, f"internal:{kind}:{object_id}".encode())

    # -- project keys ---------------------------------------------------------
    def create_project_keys(self, session: Session, project_id: str) -> ProjectKeys:
        keys = {DATA: crypto.new_key(), LOOKUP: crypto.new_key()}
        for purpose, key in keys.items():
            session.add(
                ProjectKey(
                    project_id=project_id,
                    purpose=purpose,
                    key_version=1,
                    wrapped_key=crypto.encrypt(self._master, key, _wrap_aad(project_id, purpose, 1)),
                )
            )
        return ProjectKeys(project_id, keys[DATA], keys[LOOKUP])

    def project_keys(self, session: Session, project_id: str) -> ProjectKeys:
        rows = session.scalars(select(ProjectKey).where(ProjectKey.project_id == project_id)).all()
        latest: dict[str, ProjectKey] = {}
        for row in rows:
            if row.purpose not in latest or row.key_version > latest[row.purpose].key_version:
                latest[row.purpose] = row
        if set(latest) != {DATA, LOOKUP}:
            raise KeyError("Clés du projet absentes (projet supprimé ?).")
        unwrapped = {
            p: crypto.decrypt(self._master, r.wrapped_key, _wrap_aad(project_id, p, r.key_version))
            for p, r in latest.items()
        }
        return ProjectKeys(project_id, unwrapped[DATA], unwrapped[LOOKUP])

    def shred_project_keys(self, session: Session, project_id: str) -> None:
        """Crypto-shredding: without the wrapped keys, the project's ciphertexts
        and encrypted files become unreadable even if copies survive."""
        session.execute(delete(ProjectKey).where(ProjectKey.project_id == project_id))

    # -- values ---------------------------------------------------------------
    @staticmethod
    def seal(keys: ProjectKeys, value: str, *, kind: str, object_id: str, field: str) -> bytes:
        return crypto.encrypt(keys.data, value.encode(), _aad(keys.project_id, kind, object_id, field))

    @staticmethod
    def open(keys: ProjectKeys, blob: bytes, *, kind: str, object_id: str, field: str) -> str:
        return crypto.decrypt(keys.data, blob, _aad(keys.project_id, kind, object_id, field)).decode()

    @staticmethod
    def digest(keys: ProjectKeys, value: str | bytes) -> str:
        text = value if isinstance(value, str) else value.hex()
        return crypto.lookup_digest(keys.lookup, text)


def _aad(project_id: str, kind: str, object_id: str, field: str) -> bytes:
    return f"{project_id}:{kind}:{object_id}:{field}".encode()


def _wrap_aad(project_id: str, purpose: str, version: int) -> bytes:
    return f"projkey:{project_id}:{purpose}:{version}".encode()
