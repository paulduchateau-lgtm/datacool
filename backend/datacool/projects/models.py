from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (UniqueConstraint("is_default", name="uq_projects_is_default"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    # Name and description can be sensitive ("Cession site de Lyon"): encrypted
    # under the master key, AAD bound to the project id.
    name_enc: Mapped[bytes] = mapped_column(LargeBinary)
    description_enc: Mapped[bytes | None] = mapped_column(LargeBinary)
    # projects ↔ policies reference each other (a project's own policy copy).
    # SQLite accepts the cycle at creation; a move to PostgreSQL would need
    # this key created after both tables (use_alter).
    default_policy_id: Mapped[str | None] = mapped_column(ForeignKey("policies.id"))
    language: Mapped[str] = mapped_column(String(8), default="fr")
    # True for the single default project ("Mes documents"), NULL otherwise:
    # the unique constraint allows one True and any number of NULLs.
    is_default: Mapped[bool | None] = mapped_column(Boolean, default=None)
    retention_days: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
