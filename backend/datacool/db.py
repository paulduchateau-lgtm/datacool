"""SQLite storage through SQLAlchemy.

The database never holds sensitive values in clear: those columns are
AES-GCM ciphertexts (see ``datacool.vault``). See docs/adr/0002 for why this is
application-level encryption rather than SQLCipher.
"""

import uuid
from pathlib import Path
from collections.abc import Iterator
from datetime import UTC, datetime

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def new_id() -> str:
    return uuid.uuid4().hex


def utcnow() -> datetime:
    return datetime.now(UTC)


_engine: Engine | None = None
_Session: sessionmaker[Session] | None = None


def init_engine(url: str, db_path: Path | None = None) -> Engine:
    """Opens the database and brings its schema to the latest migration."""
    global _engine, _Session
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _pragmas(dbapi_conn, _record):  # type: ignore[no-untyped-def]
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA secure_delete=ON")  # overwrite freed pages
        cur.close()

    from datacool import migrate, models  # noqa: F401  register tables

    migrate.upgrade(engine, db_path)
    _engine, _Session = engine, sessionmaker(engine, expire_on_commit=False)
    return engine


def session_factory() -> sessionmaker[Session]:
    if _Session is None:
        raise RuntimeError("Base non initialisée.")
    return _Session


def get_session() -> Iterator[Session]:
    with session_factory()() as session:
        yield session
