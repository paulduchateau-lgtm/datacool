"""Master key (KEK) providers.

The master key only wraps per-project keys and encrypts project metadata. It
never touches the database or the logs in clear.
"""

from pathlib import Path

from datacool.config import KeySource, Settings
from datacool.security import crypto

KEYCHAIN_SERVICE = "fr.datacool.app"
KEYCHAIN_ACCOUNT = "master-key"


class MasterKeyError(Exception):
    pass


def load_master_key(settings: Settings) -> bytes:
    match settings.key_source:
        case KeySource.KEYCHAIN:
            return _from_keychain()
        case KeySource.FILE:
            assert settings.master_key_file
            return _from_file(settings.master_key_file)
        case KeySource.ENV:
            if not settings.master_key_hex:
                raise MasterKeyError("DATACOOL_MASTER_KEY_HEX manquant.")
            return _decode(settings.master_key_hex)


def _from_keychain() -> bytes:
    import keyring  # imported lazily: unavailable/unused in server mode

    stored = keyring.get_password(KEYCHAIN_SERVICE, KEYCHAIN_ACCOUNT)
    if stored is None:
        # First launch on this Mac: create the key inside the Keychain.
        stored = crypto.new_key().hex()
        keyring.set_password(KEYCHAIN_SERVICE, KEYCHAIN_ACCOUNT, stored)
    return _decode(stored)


def _from_file(path: Path) -> bytes:
    if not path.exists():
        raise MasterKeyError(
            f"Clé maîtresse introuvable ({path}). Générez-la avec scripts/generate-master-key.sh."
        )
    mode = path.stat().st_mode & 0o077
    if mode:
        raise MasterKeyError("La clé maîtresse ne doit être lisible que par son propriétaire (chmod 600).")
    return _decode(path.read_text().strip())


def _decode(hex_value: str) -> bytes:
    try:
        key = bytes.fromhex(hex_value)
    except ValueError as exc:
        raise MasterKeyError("Clé maîtresse mal formée.") from exc
    if len(key) != crypto.KEY_LEN:
        raise MasterKeyError("La clé maîtresse doit faire 256 bits.")
    return key


# -- rotation (two-phase: the next key is stored before the database changes) --
NEXT_ACCOUNT = "master-key-next"


def _next_file(settings: Settings) -> Path:
    assert settings.master_key_file
    return settings.master_key_file.with_name(settings.master_key_file.name + ".next")


def load_next(settings: Settings) -> bytes | None:
    if settings.key_source is KeySource.KEYCHAIN:
        import keyring

        stored = keyring.get_password(KEYCHAIN_SERVICE, NEXT_ACCOUNT)
        return _decode(stored) if stored else None
    if settings.key_source is KeySource.FILE:
        path = _next_file(settings)
        return _from_file(path) if path.exists() else None
    return None


def store_next(settings: Settings, key: bytes) -> None:
    if settings.key_source is KeySource.KEYCHAIN:
        import keyring

        keyring.set_password(KEYCHAIN_SERVICE, NEXT_ACCOUNT, key.hex())
    elif settings.key_source is KeySource.FILE:
        import os

        path = _next_file(settings)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(key.hex())
            fh.flush()
            os.fsync(fh.fileno())
    else:
        raise MasterKeyError("Rotation impossible avec une clé fournie par l'environnement.")


def promote_next(settings: Settings) -> None:
    """The next key becomes the master key (after the database was re-encrypted)."""
    if settings.key_source is KeySource.KEYCHAIN:
        import keyring

        key = keyring.get_password(KEYCHAIN_SERVICE, NEXT_ACCOUNT)
        keyring.set_password(KEYCHAIN_SERVICE, KEYCHAIN_ACCOUNT, key)
        keyring.delete_password(KEYCHAIN_SERVICE, NEXT_ACCOUNT)
    elif settings.key_source is KeySource.FILE:
        _next_file(settings).replace(settings.master_key_file)
