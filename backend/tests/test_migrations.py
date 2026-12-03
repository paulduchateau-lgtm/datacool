import sqlite3
import stat

import pytest
from sqlalchemy import create_engine, text

from datacool import migrate


def _engine(path):
    return create_engine(f"sqlite:///{path}")


def test_fresh_database_is_at_head_and_matches_models(tmp_path):
    """Fails if a model changes without a new migration."""
    engine = _engine(tmp_path / "a.db")
    assert migrate.upgrade(engine, tmp_path / "a.db") == migrate.head()
    assert migrate.current(engine) == migrate.head()
    assert migrate.diff(engine) == []


def test_pre_migration_database_is_adopted_with_its_data(tmp_path):
    from alembic import command

    path = tmp_path / "legacy.db"
    engine = _engine(path)
    # What phase 3's create_all produced: the 0001 schema, without Alembic's table.
    with engine.begin() as conn:
        command.upgrade(migrate._config(conn), migrate.INITIAL)
        conn.execute(text("DROP TABLE alembic_version"))
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO mapping_versions (id, project_id, version, created_at) "
                          "VALUES ('a', 'p', 1, '2026-11-28')"))
    migrate.upgrade(engine, path)
    assert migrate.current(engine) == migrate.head()
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM mapping_versions")).scalar() == 1


def test_unknown_pre_migration_schema_refuses_to_start(tmp_path):
    path = tmp_path / "odd.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE projects (id TEXT PRIMARY KEY, something_else TEXT)")
    with pytest.raises(migrate.SchemaMismatch):
        migrate.upgrade(_engine(path), path)


def test_backup_before_migration_is_owner_only_and_complete(tmp_path):
    path = tmp_path / "c.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE t (x)")
        conn.execute("INSERT INTO t VALUES (42)")
    copy = migrate.backup(path, "0001")
    assert stat.S_IMODE(copy.stat().st_mode) == 0o600
    with sqlite3.connect(copy) as conn:
        assert conn.execute("SELECT x FROM t").fetchone() == (42,)


def test_app_starts_on_migrated_database_twice(settings):
    from fastapi.testclient import TestClient

    from datacool.main import create_app

    for _ in range(2):  # second start: nothing to migrate, no backup
        with TestClient(create_app(settings), base_url="http://127.0.0.1:8765") as c:
            assert c.get("/api/v1/health").status_code == 200
    assert not list(settings.data_dir.glob("*.avant-*"))


def test_0009_on_a_database_with_projects_and_foreign_keys_on(tmp_path):
    """The 0.2.0 build failed here: a batch rebuild of "projects" with
    foreign keys on, on a database that already had a project (fictive rows)."""
    from alembic import command
    from sqlalchemy import event

    path = tmp_path / "v008.db"
    engine = _engine(path)
    event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    with engine.begin() as conn:
        command.upgrade(migrate._config(conn), "0008")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO projects (id, name_enc, language, created_at, updated_at) "
                          "VALUES ('p1', x'00', 'fr', '2026-12-01', '2026-12-01')"))
        conn.execute(text("INSERT INTO policies (id, project_id, slug, name, human_review_required, rules, ner, "
                          "version, created_at) VALUES ('pol1', 'p1', 'juridique-standard', 'Juridique', 0, '{}', '{}', "
                          "1, '2026-12-01')"))
        conn.execute(text("UPDATE projects SET default_policy_id = 'pol1' WHERE id = 'p1'"))
        conn.execute(text("CREATE TABLE _alembic_tmp_projects (id TEXT)"))  # left by the failed attempt
    assert migrate.upgrade(engine, path) == migrate.head()
    assert migrate.diff(engine) == []
    with engine.connect() as conn:
        assert conn.execute(text("SELECT id, is_default FROM projects")).all() == [("p1", None)]
        assert "_alembic_tmp_projects" not in {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master"))}
