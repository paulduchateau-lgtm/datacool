"""Create, list and revoke service accounts. Tokens are shown once."""

import hashlib
import re
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from datacool.accounts.models import ServiceAccount
from datacool.accounts.scopes import SCOPES
from datacool.audit import service as audit
from datacool.db import utcnow

NAME = re.compile(r"^[a-z0-9][a-z0-9_.-]{1,47}$")


class AccountError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def create(session: Session, name: str, scopes: list[str], project_ids: list[str] | None = None) -> tuple[ServiceAccount, str]:
    if not NAME.match(name):
        raise AccountError("validation_error")
    if not scopes or any(s not in SCOPES for s in scopes):
        raise AccountError("validation_error")
    if project_ids is not None and ("admin" in scopes or not project_ids):
        raise AccountError("validation_error")  # a restricted account cannot administer
    if session.scalar(select(ServiceAccount.id).where(ServiceAccount.name == name)):
        raise AccountError("account_exists")
    token = "datacool_" + secrets.token_urlsafe(32)
    account = ServiceAccount(name=name, scopes=sorted(set(scopes)),
                             project_ids=sorted(set(project_ids)) if project_ids is not None else None,
                             token_sha256=hashlib.sha256(token.encode()).hexdigest())
    session.add(account)
    session.flush()
    audit.record(session, "service_account.created", object_type="service_account", object_id=account.id,
                 scope_count=len(account.scopes), admin="admin" in account.scopes,
                 restricted=project_ids is not None)
    session.commit()
    return account, token


def revoke(session: Session, account_id: str) -> None:
    account = session.get(ServiceAccount, account_id)
    if account is None or account.revoked_at is not None:
        raise AccountError("account_not_found")
    account.revoked_at = utcnow()
    audit.record(session, "service_account.revoked", object_type="service_account", object_id=account.id)
    session.commit()


def listing(session: Session) -> list[ServiceAccount]:
    return list(session.scalars(select(ServiceAccount).order_by(ServiceAccount.created_at)))
