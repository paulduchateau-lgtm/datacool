"""Rules per column and groups of columns sharing one referential."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class ColumnRule(Base):
    """What to do with a column. Scope by precedence: one column of one sheet
    (``sheet_digest`` set), every column with that header in a document
    (``document_id`` set), every such column in the project (both null).
    Headers can be revealing ("Notes Jean Dupont"): kept encrypted, matched
    through keyed digests."""

    __tablename__ = "column_rules"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[str | None] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    sheet_digest: Mapped[str | None] = mapped_column(String(64))
    header_digest: Mapped[str] = mapped_column(String(64), index=True)
    encrypted_header: Mapped[bytes] = mapped_column(LargeBinary)
    category: Mapped[str | None] = mapped_column(String(8))  # None: not sensitive
    # first_name | last_name | person_key | free_text | secret | None
    role: Mapped[str | None] = mapped_column(String(16))
    transformation: Mapped[str] = mapped_column(String(16))  # token fake range round scale shift generalize delete keep
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    group_id: Mapped[str | None] = mapped_column(ForeignKey("column_groups.id", ondelete="SET NULL"))
    origin: Mapped[str] = mapped_column(String(8), default="user")  # user | group
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ColumnGroup(Base):
    """Columns of different files that hold the same identifiers (e.g.
    clients.xlsx > customer_id and factures.csv > client_ref): one category,
    one transformation, so a value gets the same pseudonym or fake value in
    every file and joins keep working."""

    __tablename__ = "column_groups"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(8))
    transformation: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    dissolved: Mapped[bool] = mapped_column(Boolean, default=False)
