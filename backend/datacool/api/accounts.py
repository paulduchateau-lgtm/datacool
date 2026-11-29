"""Service accounts (admin only)."""

from datetime import datetime

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from datacool.accounts import service
from datacool.api.deps import require_auth
from datacool.api.errors import ApiError
from datacool.db import get_session

router = APIRouter(prefix="/api/v1/service-accounts", dependencies=[Depends(require_auth)])


class AccountIn(BaseModel):
    name: str = Field(pattern=r"^[a-z0-9][a-z0-9_.-]{1,47}$")
    scopes: list[str] = Field(min_length=1, max_length=8)
    project_ids: list[str] | None = Field(default=None, max_length=500,
                                          description="Projects this account can see (default: all).")


class AccountOut(BaseModel):
    id: str
    name: str
    scopes: list[str]
    project_ids: list[str] | None
    created_at: datetime
    revoked_at: datetime | None


class CreatedAccount(AccountOut):
    token: str = Field(description="Shown once. Only its SHA-256 is stored.")


@router.post("", response_model=CreatedAccount, status_code=status.HTTP_201_CREATED)
def create(body: AccountIn, s: Session = Depends(get_session)):
    try:
        account, token = service.create(s, body.name, body.scopes, body.project_ids)
    except service.AccountError as exc:
        raise ApiError(exc.code) from exc
    return {**AccountOut.model_validate(account, from_attributes=True).model_dump(), "token": token}


@router.get("", response_model=list[AccountOut])
def index(s: Session = Depends(get_session)):
    return service.listing(s)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke(account_id: str, s: Session = Depends(get_session)):
    try:
        service.revoke(s, account_id)
    except service.AccountError as exc:
        raise ApiError(exc.code) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
