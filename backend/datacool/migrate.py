"""Schema migrations, applied at startup.

- Empty database: upgraded to the latest revision.
- Database already versioned: pending revisions applied, after a backup
  copy of the file (SQLite online backup, owner-only permissions).
- Database created before migrations existed (``create_all``, phases 2-3):
  adopted only if its schema is exactly the initial revision's; otherwise
  Datacool refuses to start rather than guess.
"""

import logging
import os
import sqlite3
import warnings
from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, inspect

log = logging.getLogger("datacool.migrate")
INITIAL = "0001"


class SchemaMismatch(RuntimeError):
    pass


def _config(connection) -> Config:  # type: ignore[no-untyped-def]
    cfg = Config()
    cfg.set_main_option("script_location", "datacool:migrations")
    cfg.attributes["connection"] = connection
    return cfg


def head() -> str:
    return ScriptDirectory.from_config(_config(None)).get_current_head() or ""


def current(engine: Engine) -> str | None:
    with engine.connect() as conn:
        return MigrationContext.configure(conn).get_current_revision()


def diff(engine: Engine) -> list:  # type: ignore[type-arg]
    """Differences between the database and the ORM models (empty = in sync)."""
    from datacool import models  # noqa: F401
    from datacool.db import Base

    with engine.connect() as conn, warnings.catch_warnings():
        # Known projects <-> policies cycle (see datacool/projects/models.py).
        warnings.filterwarnings("ignore", message="Cannot correctly sort tables")
        ctx = MigrationContext.configure(conn, opts={"compare_type": True, "render_as_batch": True})
        return [d for d in compare_metadata(ctx, Base.metadata) if not _ignored(d)]


def new_revision(message: str) -> None:
    """Developer command: autogenerate a revision from the model changes,
    against a database at the current head."""
    from sqlalchemy import create_engine

    engine = create_engine("sqlite://")
    with engine.begin() as conn, warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Cannot correctly sort tables")
        cfg = _config(conn)
        command.upgrade(cfg, "head")
        number = f"{int(head() or 0) + 1:04d}"
        command.revision(cfg, message=message, autogenerate=True, rev_id=number)


def _ignored(d) -> bool:  # type: ignore[no-untyped-def]
    # SQLite reports no difference that matters for these: Alembic's own table.
    return isinstance(d, tuple) and d[0] == "remove_table" and d[1].name == "alembic_version"


def upgrade(engine: Engine, db_path: Path | None) -> str:
    tables = set(inspect(engine).get_table_names())
    revision = current(engine)
    target = head()
    if revision is None and tables - {"alembic_version"}:
        _adopt_legacy(engine)
        revision = INITIAL
    if revision == target:
        return target
    if revision is not None and db_path is not None and db_path.exists():
        backup(db_path, revision)
    with engine.begin() as conn:
        command.upgrade(_config(conn), "head")
    log.info("Schéma migré de %s à %s", revision or "vide", target)
    return target


def _adopt_legacy(engine: Engine) -> None:
    """A pre-migration database is stamped as the initial revision only if
    its schema matches it exactly."""
    with engine.begin() as conn:
        cfg = _config(conn)
        script = ScriptDirectory.from_config(cfg)
        if script.get_revision(INITIAL) is None:
            raise SchemaMismatch("initial_revision_missing")
    from datacool import models  # noqa: F401

    initial_diff = _diff_against_initial(engine)
    if initial_diff:
        raise SchemaMismatch(
            "Base créée avant les migrations et différente du schéma initial : "
            "sauvegardez-la puis recréez-la (aucune migration automatique possible)."
        )
    with engine.begin() as conn:
        command.stamp(_config(conn), INITIAL)
    log.warning("Base antérieure aux migrations adoptée comme révision %s", INITIAL)


def _diff_against_initial(engine: Engine) -> list:  # type: ignore[type-arg]
    """Build the initial revision in memory and compare schemas table by table."""
    from sqlalchemy import create_engine

    reference = create_engine("sqlite://")
    with reference.begin() as conn:
        command.upgrade(_config(conn), INITIAL)
    out = []
    ref, real = inspect(reference), inspect(engine)
    for table in set(ref.get_table_names()) | set(real.get_table_names()):
        if table == "alembic_version":
            continue
        cols_ref = {c["name"]: str(c["type"]) for c in ref.get_columns(table)} if table in ref.get_table_names() else {}
        cols_real = {c["name"]: str(c["type"]) for c in real.get_columns(table)} if table in real.get_table_names() else {}
        if cols_ref != cols_real:
            out.append(table)
    return out


def backup(db_path: Path, revision: str) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = db_path.with_name(f"{db_path.name}.avant-{revision}-{stamp}")
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    with sqlite3.connect(db_path) as src, sqlite3.connect(target) as dst:
        src.backup(dst)
    log.info("Sauvegarde avant migration : %s", target.name)
    return target
