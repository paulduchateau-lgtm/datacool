"""projet par defaut

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-01 21:36:49.657370
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0009'
down_revision: str | None = '0008'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Plain ADD COLUMN and CREATE INDEX: a batch rebuild of "projects" fails on a
    # real database (foreign keys on: the referenced table cannot be dropped).
    # The 0.2.0 build tried that and may have left its temporary table behind.
    op.execute("DROP TABLE IF EXISTS _alembic_tmp_projects")
    op.add_column("projects", sa.Column("is_default", sa.Boolean(), nullable=True))
    op.create_index("uq_projects_is_default", "projects", ["is_default"], unique=True)


def downgrade() -> None:
    op.drop_index("uq_projects_is_default", table_name="projects")
    op.drop_column("projects", "is_default")
