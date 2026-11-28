from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class ValidationResult(Base):
    """Outcome of an automatic check on a document (Phase 3/5).

    ``details`` holds technical identifiers only (check code, page, entity id),
    never original values.
    """

    __tablename__ = "validation_results"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    check_code: Mapped[str] = mapped_column(String(48))
    severity: Mapped[str] = mapped_column(String(16))  # blocking | warning | info
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(16), default="open")  # open | resolved
    resolution: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
