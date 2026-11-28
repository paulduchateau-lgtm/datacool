"""Vault tables: wrapped project keys and pseudonym mappings.

The vault is the only place that allows re-identification. It is separate from
the audit log, which stores technical identifiers only.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class ProjectKey(Base):
    """A per-project data key, wrapped (AES-GCM) under the master key.

    purpose = "data" encrypts values and files; purpose = "lookup" keys the
    HMAC digests. Deleting the rows crypto-shreds the project.
    """

    __tablename__ = "project_keys"
    __table_args__ = (UniqueConstraint("project_id", "purpose", "key_version"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    purpose: Mapped[str] = mapped_column(String(8))
    key_version: Mapped[int] = mapped_column(Integer, default=1)
    wrapped_key: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MappingVersion(Base):
    """Immutable snapshot number of the mapping table, referenced by exports so
    an old export stays restorable after later edits."""

    __tablename__ = "mapping_versions"
    __table_args__ = (UniqueConstraint("project_id", "version"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Mapping(Base):
    """pseudonym → original value, append-only. A pseudonym is never reused
    for another entity; restoring with version N reads the newest row whose
    version is <= N."""

    __tablename__ = "mappings"
    __table_args__ = (UniqueConstraint("project_id", "pseudonym", "mapping_version"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    entity_id: Mapped[str] = mapped_column(ForeignKey("entities.id", ondelete="CASCADE"), index=True)
    pseudonym: Mapped[str] = mapped_column(String(64))
    strategy: Mapped[str] = mapped_column(String(16))  # token, fake, range, shift, delete, keep
    # The original value as of this version. Kept on the mapping row (not only
    # on the entity) so that later corrections never change an old export.
    encrypted_original_value: Mapped[bytes] = mapped_column(LargeBinary)
    encrypted_transformation_parameters: Mapped[bytes | None] = mapped_column(LargeBinary)
    mapping_version: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
