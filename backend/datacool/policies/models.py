from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from datacool.db import Base, new_id, utcnow


class Policy(Base):
    """A privacy policy: per-category detection and transformation rules.

    ``project_id`` is null for reusable templates. Rules never contain
    original values; dictionary terms live in the vault (Phase 3).
    """

    __tablename__ = "policies"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    project_id: Mapped[str | None] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    slug: Mapped[str] = mapped_column(String(48))
    name: Mapped[str] = mapped_column(String(80))
    version: Mapped[int] = mapped_column(Integer, default=1)
    human_review_required: Mapped[bool] = mapped_column(Boolean, default=False)
    # {category: {"detect": bool, "transformation": str, "if_uncertain": str}}
    rules: Mapped[dict] = mapped_column(JSON)
    # Level 2 engine: {"model": str, "threshold": float, "labels": {label sent to the model: category}}.
    # Labels are configurable per project (e.g. "site industriel": "LOC").
    ner: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PolicyVersion(Base):
    """Immutable snapshot of a project's policy at each version, so the rules
    behind any export or transmission (which record the version) can be read
    back later."""

    __tablename__ = "policy_versions"
    __table_args__ = (UniqueConstraint("policy_id", "version"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    policy_id: Mapped[str] = mapped_column(ForeignKey("policies.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    human_review_required: Mapped[bool] = mapped_column(Boolean)
    rules: Mapped[dict] = mapped_column(JSON)
    ner: Mapped[dict] = mapped_column(JSON)
    actor_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
