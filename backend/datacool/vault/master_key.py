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
