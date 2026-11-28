"""Process-wide services, built once at startup."""

from dataclasses import dataclass

from datacool.config import Settings
from datacool.storage.blobs import BlobStore
from datacool.vault.service import Vault


@dataclass
class AppContext:
    settings: Settings
    vault: Vault
    blobs: BlobStore


_ctx: AppContext | None = None


def set_context(ctx: AppContext) -> None:
    global _ctx
    _ctx = ctx


def get_context() -> AppContext:
    if _ctx is None:
        raise RuntimeError("Contexte applicatif non initialisé.")
    return _ctx
