"""Cryptographic primitives. No home-made crypto: AES-256-GCM and HMAC-SHA256
from the ``cryptography`` package only.

Ciphertext format (versioned so keys/algorithms can rotate):
    b"\x01" + nonce(12) + AES-GCM(ciphertext || tag)

Associated data (AAD) binds a ciphertext to its context (project, object type,
field), so a value copied into another row or project fails to decrypt.
"""

import hashlib
import hmac
import os
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VERSION = b"\x01"
NONCE_LEN = 12
KEY_LEN = 32


class DecryptionError(Exception):
    """Raised when a ciphertext is tampered with, truncated or bound to another context."""


def new_key() -> bytes:
    return secrets.token_bytes(KEY_LEN)


def encrypt(key: bytes, plaintext: bytes, aad: bytes) -> bytes:
    _check_key(key)
    nonce = os.urandom(NONCE_LEN)
    return VERSION + nonce + AESGCM(key).encrypt(nonce, plaintext, aad)


def decrypt(key: bytes, blob: bytes, aad: bytes) -> bytes:
    _check_key(key)
    if len(blob) < 1 + NONCE_LEN + 16 or blob[:1] != VERSION:
        raise DecryptionError("Format de chiffré inconnu.")
    nonce, body = blob[1 : 1 + NONCE_LEN], blob[1 + NONCE_LEN :]
    try:
        return AESGCM(key).decrypt(nonce, body, aad)
    except Exception as exc:  # InvalidTag
        raise DecryptionError("Chiffré altéré ou contexte incorrect.") from exc


def lookup_digest(key: bytes, value: str) -> str:
    """Keyed digest used to find identical values without storing them.

    A plain unsalted hash would allow dictionary attacks on names; HMAC with a
    per-project secret key does not.
    """
    _check_key(key)
    return hmac.new(key, value.encode("utf-8"), hashlib.sha256).hexdigest()


def _check_key(key: bytes) -> None:
    if len(key) != KEY_LEN:
        raise ValueError("Clé de 256 bits attendue.")
