import pytest

from datacool.db import init_engine, session_factory
from datacool.security import crypto
from datacool.vault.service import Vault


def test_roundtrip_and_tamper():
    key = crypto.new_key()
    blob = crypto.encrypt(key, b"Jean Dupont", b"ctx")
    assert b"Jean Dupont" not in blob
    assert crypto.decrypt(key, blob, b"ctx") == b"Jean Dupont"
    tampered = blob[:-1] + bytes([blob[-1] ^ 1])
    with pytest.raises(crypto.DecryptionError):
        crypto.decrypt(key, tampered, b"ctx")


def test_aad_binds_context():
    key = crypto.new_key()
    blob = crypto.encrypt(key, b"value", b"project-a:entity:1:value")
    with pytest.raises(crypto.DecryptionError):
        crypto.decrypt(key, blob, b"project-b:entity:1:value")


def test_nonce_is_random():
    key = crypto.new_key()
    assert crypto.encrypt(key, b"x", b"") != crypto.encrypt(key, b"x", b"")


def test_lookup_digest_is_keyed():
    a, b = crypto.new_key(), crypto.new_key()
    assert crypto.lookup_digest(a, "Jean Dupont") == crypto.lookup_digest(a, "Jean Dupont")
    assert crypto.lookup_digest(a, "Jean Dupont") != crypto.lookup_digest(b, "Jean Dupont")


def test_project_keys_wrap_and_shred(tmp_path):
    init_engine(f"sqlite:///{tmp_path / 'db.sqlite3'}")
    vault = Vault(crypto.new_key())
    from datacool.projects.models import Project

    with session_factory()() as s:
        p = Project(name_enc=b"x")
        s.add(p)
        s.flush()
        created = vault.create_project_keys(s, p.id)
        s.commit()
        assert vault.project_keys(s, p.id) == created
        vault.shred_project_keys(s, p.id)
        s.commit()
        with pytest.raises(KeyError):
            vault.project_keys(s, p.id)


def test_wrong_master_key_cannot_unwrap(tmp_path):
    init_engine(f"sqlite:///{tmp_path / 'db.sqlite3'}")
    from datacool.projects.models import Project

    with session_factory()() as s:
        p = Project(name_enc=b"x")
        s.add(p)
        s.flush()
        Vault(crypto.new_key()).create_project_keys(s, p.id)
        s.commit()
        with pytest.raises(crypto.DecryptionError):
            Vault(crypto.new_key()).project_keys(s, p.id)
