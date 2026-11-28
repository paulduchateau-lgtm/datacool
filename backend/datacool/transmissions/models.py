from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class Transmission(Base):
    """A pseudonymisation of a text sent by a client, e.g. before a call to
    an external LLM. There is deliberately no text column: neither the
    original nor the pseudonymised text is kept. Only the versions needed
    to restore the answer, and codes and counts."""

    __tablename__ = "transmissions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16))  # passed | blocked | engine_unavailable
    policy_version: Mapped[int] = mapped_column(Integer)
    mapping_version: Mapped[int | None] = mapped_column(Integer)
    engines: Mapped[str] = mapped_column(String(160))
    date_shift: Mapped[bool] = mapped_column(default=False)
    # Codes and counts only: {"checks": [...], "strategies": {...}, "characters": n}.
    report: Mapped[dict] = mapped_column(JSON, default=dict)
    # Client-supplied correlation codes (e.g. a conversation id), never content.
    context: Mapped[dict] = mapped_column(JSON, default=dict)
    actor_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
