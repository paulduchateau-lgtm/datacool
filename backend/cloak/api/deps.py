import hashlib
import hmac

from fastapi import Depends, Header

from cloak.api.errors import ApiError
from cloak.config import Mode
from cloak.context import AppContext, get_context


def ctx() -> AppContext:
    return get_context()


def require_auth(app: AppContext = Depends(ctx), authorization: str | None = Header(default=None)) -> str | None:
    """Mac mode: single local user, protected by localhost binding and the
    Host check. Server mode: bearer token compared against its SHA-256."""
    if app.settings.mode is Mode.MAC:
        return None
    if not authorization or not authorization.startswith("Bearer "):
        raise ApiError("unauthorized")
    given = hashlib.sha256(authorization.removeprefix("Bearer ").encode()).hexdigest()
    if not hmac.compare_digest(given, app.settings.api_token_sha256 or ""):
        raise ApiError("invalid_token")
    return "api-token"
