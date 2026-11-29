from datetime import datetime

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class ServiceAccount(Base):
    """A client application (e.g. "mission-os"). Only the SHA-256 of its token
    is stored: the token itself is shown once, at creation."""

    __tablename__ = "service_accounts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(48), unique=True)  # stable code, safe for logs
    token_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    scopes: Mapped[list[str]] = mapped_column(JSON)
    # None: every project. Otherwise the only projects this account can see;
    # others answer "not found" (their existence is not revealed).
    project_ids: Mapped[list[str] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
