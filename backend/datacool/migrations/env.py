"""Alembic environment. The connection is passed in by ``datacool.db`` (the
same engine, with its pragmas); no URL is read from a config file."""

from alembic import context

from datacool import models  # noqa: F401  registers every table
from datacool.db import Base

config = context.config
connection = config.attributes["connection"]
context.configure(
    connection=connection,
    target_metadata=Base.metadata,
    # SQLite cannot ALTER most things: batch mode rebuilds tables when needed.
    render_as_batch=True,
    compare_type=True,
)
with context.begin_transaction():
    context.run_migrations()
