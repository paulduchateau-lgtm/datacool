"""``datacool keys rotate-master`` and ``datacool keys rotate-project``.
Run with the service stopped: a job holding the old key could otherwise
write data under a key that no longer exists."""

import logging

from sqlalchemy import select

from datacool.config import Settings
from datacool.security import crypto
from datacool.vault import master_key
from datacool.vault.models import ProjectKey
from datacool.vault.rotation import rotate_master, rotate_project_data_key
from datacool.vault.service import Vault

log = logging.getLogger("datacool.keys")


def opens(session, key: bytes) -> bool:  # type: ignore[no-untyped-def]
    """True if ``key`` unwraps the project keys (or there are none yet)."""
    row = session.scalars(select(ProjectKey).limit(1)).first()
    if row is None:
        return True
    from datacool.vault.service import _wrap_aad

    try:
        crypto.decrypt(key, row.wrapped_key, _wrap_aad(row.project_id, row.purpose, row.key_version))
    except crypto.DecryptionError:
        return False
    return True


def select_master(settings: Settings, session) -> bytes:  # type: ignore[no-untyped-def]
    """Startup: the master key, or the pending next key if a rotation was
    interrupted after the database changed (the next key is then promoted)."""
    current = master_key.load_master_key(settings)
    if opens(session, current):
        return current
    pending = master_key.load_next(settings)
    if pending is not None and opens(session, pending):
        log.warning("Rotation de clé maîtresse interrompue : la nouvelle clé est promue.")
        master_key.promote_next(settings)
        return pending
    raise master_key.MasterKeyError("La clé maîtresse n'ouvre pas les clés de projet.")


def rotate_master_key(settings: Settings) -> dict:
    from datacool import migrate
    from datacool.db import session_factory

    with session_factory()() as s:
        old = select_master(settings, s)
        migrate.backup(settings.db_path, "rotation-cle-maitresse")
        new = crypto.new_key()
        master_key.store_next(settings, new)  # 1. key safe before the database changes
        counts = rotate_master(s, old, new)
        s.commit()  # 2. database re-encrypted
        master_key.promote_next(settings)  # 3. new key in place
        if not opens(s, master_key.load_master_key(settings)):
            raise master_key.MasterKeyError("Vérification après rotation en échec.")
    return counts


def rotate_project_key(settings: Settings, project_id: str) -> dict:
    from datacool import migrate
    from datacool.db import session_factory
    from datacool.storage.blobs import BlobStore

    blobs = BlobStore(settings.blob_dir)
    with session_factory()() as s:
        vault = Vault(select_master(settings, s))
        migrate.backup(settings.db_path, "rotation-cle-projet")
        counts, stale = rotate_project_data_key(s, vault, blobs, project_id)
        s.commit()
        for ref in stale:  # old files deleted only once the new state is committed
            blobs.delete(project_id, ref)
    return counts
