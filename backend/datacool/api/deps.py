import hashlib
import hmac

from fastapi import Depends, Header, Request
from sqlalchemy import select

from datacool.accounts.actor import BOOTSTRAP, LOCAL, Actor, current
from datacool.accounts.models import ServiceAccount
from datacool.accounts.scopes import required_scope
from datacool.api.errors import ApiError
from datacool.config import Mode
from datacool.context import AppContext, get_context
from datacool.db import session_factory


def ctx() -> AppContext:
    return get_context()


def authenticate(app: AppContext, authorization: str | None) -> Actor:
    """Mac mode: single local user, protected by localhost binding, the Host
    check and the CSRF header. Server mode: bearer token, matched by its
    SHA-256 against the bootstrap admin token or a service account."""
    if app.settings.mode is Mode.MAC:
        return LOCAL
    if not authorization or not authorization.startswith("Bearer "):
        raise ApiError("unauthorized")
    given = hashlib.sha256(authorization.removeprefix("Bearer ").encode()).hexdigest()
    if app.settings.api_token_sha256 and hmac.compare_digest(given, app.settings.api_token_sha256):
        return BOOTSTRAP
    with session_factory()() as s:
        account = s.scalars(select(ServiceAccount).where(ServiceAccount.token_sha256 == given,
                                                         ServiceAccount.revoked_at.is_(None))).first()
    if account is None:
        raise ApiError("invalid_token")
    projects = frozenset(account.project_ids) if account.project_ids is not None else None
    return Actor(account.id, account.name, frozenset(account.scopes), projects)


async def require_auth(request: Request, app: AppContext = Depends(ctx),
                       authorization: str | None = Header(default=None)) -> Actor:
    """Authenticates, then checks the scope the route requires
    (``datacool.accounts.scopes``). Unlisted routes are admin-only.

    Async on purpose: the actor is set in the request's own context, which
    the (sync) route then inherits; a sync dependency would run in another
    thread and the value would be lost."""
    actor = authenticate(app, authorization)
    route = request.scope.get("route")
    scope = required_scope(request.method, getattr(route, "path", ""))
    if not actor.allows(scope):
        raise ApiError("forbidden_scope", details={"required": scope})
    project_id = request.path_params.get("project_id")
    if project_id is not None and not actor.sees(project_id):
        raise ApiError("project_not_found")  # same answer as a project that does not exist
    current.set(actor)
    request.state.actor = actor
    return actor
