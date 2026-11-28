from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class Export(Base):
    """One export batch. ``report`` holds codes and counts only (no values);
    the archive itself is stored encrypted and never contains mappings."""

    __tablename__ = "exports"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    policy_version: Mapped[int] = mapped_column(Integer)
    mapping_version: Mapped[int] = mapped_column(Integer)
    # {document_id: extraction_version}
    document_versions: Mapped[dict[str, int]] = mapped_column(JSON)
    format: Mapped[str] = mapped_column(String(16))
    validation_status: Mapped[str] = mapped_column(String(16))  # passed | partial | blocked
    report: Mapped[dict] = mapped_column(JSON, default=dict)
    blob_ref: Mapped[str | None] = mapped_column(String(64))
    file_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
