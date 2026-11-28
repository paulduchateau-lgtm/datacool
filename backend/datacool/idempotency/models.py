from datetime import datetime

from sqlalchemy import DateTime, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class IdempotencyRecord(Base):
    """One write request identified by its key. The stored response is
    encrypted under the master key (it may contain values) and expires."""

    __tablename__ = "idempotency_records"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    # sha256(client, method, path, key): unique, so a replay race loses cleanly.
    scope_hash: Mapped[str] = mapped_column(String(64), unique=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default="in_progress")  # in_progress | done
    response_status: Mapped[int | None] = mapped_column(Integer)
    encrypted_response: Mapped[bytes | None] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
