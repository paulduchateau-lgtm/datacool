from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from cloak.db import Base, new_id, utcnow


class DocumentStatus(StrEnum):
    IMPORTED = "imported"  # stored encrypted, not yet extracted (Phase 3)
    REJECTED = "rejected"
    PROCESSING = "processing"
    READY = "ready"
    EXCEPTION = "exception"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    filename_enc: Mapped[bytes] = mapped_column(LargeBinary)
    mime_type: Mapped[str] = mapped_column(String(128))
    size_bytes: Mapped[int] = mapped_column(Integer)
    # Keyed digest (HMAC, project lookup key), not a plain SHA-256: a plain hash
    # would let anyone holding a candidate file confirm its presence.
    content_digest: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(16), default=DocumentStatus.IMPORTED)
    rejection_reason: Mapped[str | None] = mapped_column(String(64))
    blob_ref: Mapped[str] = mapped_column(String(64))
    extraction_version: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
