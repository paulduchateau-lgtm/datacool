"""Who is acting, for the audit log. Set per request by the auth
dependency, carried into background jobs through their payload."""

from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class Actor:
    id: str  # account id, "local" (Mac mode) or "bootstrap-admin"
    name: str
    scopes: frozenset[str]
    projects: frozenset[str] | None = None  # None: all projects

    def allows(self, scope: str) -> bool:
        return "admin" in self.scopes or scope in self.scopes

    def sees(self, project_id: str | None) -> bool:
        return self.projects is None or project_id in self.projects


LOCAL = Actor("local", "local", frozenset({"admin"}))
BOOTSTRAP = Actor("bootstrap-admin", "bootstrap-admin", frozenset({"admin"}))
current: ContextVar[Actor | None] = ContextVar("datacool_actor", default=None)
