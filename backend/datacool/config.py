"""Application settings.

Two deployment modes:
- ``mac``: single user, backend bound to 127.0.0.1, master key in the macOS Keychain.
- ``server``: Docker behind a reverse proxy, bearer-token auth required, master key
  read from a mounted secret file.
"""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Mode(StrEnum):
    MAC = "mac"
    SERVER = "server"


class KeySource(StrEnum):
    KEYCHAIN = "keychain"
    FILE = "file"
    # Only for automated tests. Refused outside of tests by the validator below.
    ENV = "env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DATACOOL_", env_file=None)

    mode: Mode = Mode.MAC
    data_dir: Path = Field(default_factory=lambda: Path.home() / "Library/Application Support/Datacool")
    host: str = "127.0.0.1"
    port: int = 8765

    key_source: KeySource = KeySource.KEYCHAIN
    master_key_file: Path | None = None
    master_key_hex: str | None = None  # KeySource.ENV only
    allow_env_key: bool = False

    # Server mode: SHA-256 hex digest of the API token. The token itself is never stored.
    api_token_sha256: str | None = None

    max_upload_bytes: int = 200 * 1024 * 1024
    # A processing job stops (code time_limit_exceeded) beyond this duration.
    max_job_seconds: int = 3600
    # GLiNER child process stopped after this many idle seconds; 0 = kept loaded (ADR 0019).
    ner_idle_seconds: int = Field(default=900, ge=0)
    # Logs keep exception types and stacks, never messages, unless this is set.
    log_exception_details: bool = False
    # Extra origins allowed to send write requests (server mode: the public
    # https URL served by Caddy; development: the Vite dev server).
    allowed_origins: list[str] = Field(default_factory=list)
    # Mac mode: exports may be written directly into this folder (or below).
    # GLiNER models, downloaded at install time by ``datacool models download``.
    models_dir: Path | None = None  # default: <data_dir>/models
    # Built frontend (frontend/dist), served on the same origin as the API.
    frontend_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[2] / "frontend" / "dist")
    export_root: Path = Field(default_factory=lambda: Path.home() / "Datacool" / "Exports")
    job_workers: int = 2

    @model_validator(mode="after")
    def _check(self) -> "Settings":
        if self.mode is Mode.MAC and self.host not in {"127.0.0.1", "::1", "localhost"}:
            raise ValueError("En mode mac, le backend n'écoute que sur localhost.")
        if self.mode is Mode.SERVER and not self.api_token_sha256:
            raise ValueError("En mode serveur, DATACOOL_API_TOKEN_SHA256 est obligatoire.")
        if self.key_source is KeySource.FILE and not self.master_key_file:
            raise ValueError("DATACOOL_MASTER_KEY_FILE est requis avec key_source=file.")
        if self.key_source is KeySource.ENV and not self.allow_env_key:
            raise ValueError("key_source=env est réservé aux tests.")
        return self

    @property
    def model_root(self) -> Path:
        return self.models_dir or self.data_dir / "models"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "datacool.sqlite3"

    @property
    def blob_dir(self) -> Path:
        return self.data_dir / "blobs"

    @property
    def tmp_dir(self) -> Path:
        return self.data_dir / "tmp"


@lru_cache
def get_settings() -> Settings:
    return Settings()
