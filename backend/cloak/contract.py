"""The OpenAPI document of API v1 is a contract, committed in
``docs/openapi-v1.json``. A test fails when the live API differs from it:
changing the API means regenerating the file on purpose (``cloak api
openapi``) and reviewing the diff, never by accident."""

import json
import tempfile
from pathlib import Path

CONTRACT = Path(__file__).resolve().parents[2] / "docs" / "openapi-v1.json"


def current_openapi() -> dict:
    from cloak.config import KeySource, Settings
    from cloak.main import create_app
    from cloak.security import crypto

    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(data_dir=Path(tmp), key_source=KeySource.ENV, allow_env_key=True,
                            master_key_hex=crypto.new_key().hex(), frontend_dir=Path(tmp) / "none")
        return create_app(settings).openapi()


def render(spec: dict) -> str:
    return json.dumps(spec, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_openapi() -> Path:
    CONTRACT.write_text(render(current_openapi()))
    return CONTRACT
