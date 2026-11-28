"""Entities, their occurrences in documents, aliases and merge suggestions.

Entities exist only for reversible categories (token): deleted values keep no
correspondence, and kept or generalised values (amounts, dates) need none.
"""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class Entity(Base):
    __tablename__ = "entities"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    entity_type: Mapped[str] = mapped_column(String(8))  # PER ORG PRJ MAIL TEL REF MNT LOC DATE
    encrypted_canonical_value: Mapped[bytes] = mapped_column(LargeBinary)
    canonical_lookup_digest: Mapped[str] = mapped_column(String(64), index=True)
    confidence: Mapped[float | None] = mapped_column(Float)
    # pending | auto | confirmed | keep (left in clear for the whole project)
    review_status: Mapped[str] = mapped_column(String(16), default="auto")
    # Set when a person attached this entity to another one: the target's
    # pseudonym is used from then on; this entity's pseudonym stays restorable.
    merged_into_id: Mapped[str | None] = mapped_column(ForeignKey("entities.id", ondelete="SET NULL"))
    # True for partial forms ("J. Dupont", "M. Dupont") resolved to no one.
    partial: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class EntityOccurrence(Base):
    __tablename__ = "entity_occurrences"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    entity_id: Mapped[str | None] = mapped_column(ForeignKey("entities.id", ondelete="SET NULL"), index=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(8))
    secret: Mapped[bool] = mapped_column(Boolean, default=False)
    fragment_index: Mapped[int] = mapped_column(Integer)
    page_number: Mapped[int | None] = mapped_column(Integer)
    text_start: Mapped[int] = mapped_column(Integer)
    text_end: Mapped[int] = mapped_column(Integer)
    bounding_box: Mapped[list[float] | None] = mapped_column(JSON)
    sheet_name_enc: Mapped[bytes | None] = mapped_column(LargeBinary)
    row_index: Mapped[int | None] = mapped_column(Integer)
    column_index: Mapped[int | None] = mapped_column(Integer)
    json_path_enc: Mapped[bytes | None] = mapped_column(LargeBinary)
    detector: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[float | None] = mapped_column(Float)
    # Structured data: value used for resolution when it differs from the cell
    # (composite identity "Prénom Nom"), the row key that disambiguates
    # homonyms (e.g. an employee number, as a keyed digest), and the column
    # rule that decides the transformation.
    encrypted_resolution_value: Mapped[bytes | None] = mapped_column(LargeBinary)
    encrypted_row_key: Mapped[bytes | None] = mapped_column(LargeBinary)
    column_rule_id: Mapped[str | None] = mapped_column(String(32))
    role: Mapped[str | None] = mapped_column(String(16))
    # Mention-level decision by a person: None (policy applies) | keep | transform
    decision: Mapped[str | None] = mapped_column(String(16))
    review_status: Mapped[str] = mapped_column(String(16), default="auto")


class EntityAlias(Base):
    """Another written form of an entity. Validated aliases make a person's
    merge decision survive re-processing."""

    __tablename__ = "entity_aliases"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    entity_id: Mapped[str] = mapped_column(ForeignKey("entities.id", ondelete="CASCADE"), index=True)
    encrypted_alias_value: Mapped[bytes] = mapped_column(LargeBinary)
    alias_lookup_digest: Mapped[str] = mapped_column(String(64), index=True)
    validation_status: Mapped[str] = mapped_column(String(16), default="suggested")


class EntitySuggestion(Base):
    """A possible identity link, never applied without a person's decision."""

    __tablename__ = "entity_suggestions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    entity_id: Mapped[str] = mapped_column(ForeignKey("entities.id", ondelete="CASCADE"), index=True)
    candidate_id: Mapped[str] = mapped_column(ForeignKey("entities.id", ondelete="CASCADE"))
    reason: Mapped[str] = mapped_column(String(32))  # initial | surname | prefix | abbreviation
    status: Mapped[str] = mapped_column(String(16), default="open")  # open | accepted | rejected


class DictionaryTerm(Base):
    """Level 4: a term supplied by the user (collaborator, client, site...)."""

    __tablename__ = "dictionary_terms"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(8))
    encrypted_value: Mapped[bytes] = mapped_column(LargeBinary)
    lookup_digest: Mapped[str] = mapped_column(String(64), index=True)
    # Where the term comes from ("manual", "import", or an external application
    # name) and, encrypted, the identifier it has there.
    source: Mapped[str] = mapped_column(String(32), default="manual")
    encrypted_external_id: Mapped[bytes | None] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EntityExternalRef(Base):
    """Identifier of an entity in a client application (e.g. Mission OS's
    person "per-104"). The client is the source of truth for its entities;
    Datacool for their pseudonyms. The identifier is encrypted (it can itself be
    revealing, e.g. an e-mail) and found through a keyed digest."""

    __tablename__ = "entity_external_refs"
    __table_args__ = (UniqueConstraint("project_id", "source", "external_id_digest"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    entity_id: Mapped[str] = mapped_column(ForeignKey("entities.id", ondelete="CASCADE"), index=True)
    source: Mapped[str] = mapped_column(String(32))  # client code, e.g. "mission-os"
    external_id_digest: Mapped[str] = mapped_column(String(64))
    encrypted_external_id: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
