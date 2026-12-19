"""Repite la suite con bases efímeras si se proporciona un DSN local de pruebas."""
import os
from pathlib import Path
from uuid import uuid4

import pytest


@pytest.fixture
def postgres_database():
    dsn = os.getenv("AGUILA_TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip("Requiere AGUILA_TEST_POSTGRES_DSN local")
    import psycopg
    from psycopg import sql
    from psycopg.conninfo import conninfo_to_dict, make_conninfo

    config = conninfo_to_dict(dsn)
    if config.get("host") != "127.0.0.1" or config.get("hostaddr", "127.0.0.1") != "127.0.0.1":
        pytest.fail("Usar solo PostgreSQL local en 127.0.0.1")
    name = "aguila_test_" + uuid4().hex
    test_dsn = make_conninfo(dsn, dbname=name)
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            with psycopg.connect(test_dsn, autocommit=True) as db:
                migrations = Path(__file__).resolve().parents[1] / "supabase" / "migrations"
                for migration in sorted(migrations.glob("*.sql")):
                    db.execute(migration.read_text(encoding="utf-8-sig"))
            yield test_dsn
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


@pytest.fixture(autouse=True)
def storage_engine(request, monkeypatch):
    if not os.getenv("AGUILA_TEST_POSTGRES_DSN"):
        return
    from aguila.backend.storage import AguilaV2Storage

    original = AguilaV2Storage.__init__

    def use_test_database(self, db_path, **kwargs):
        if kwargs.get("engine", "sqlite") == "sqlite" and ("scope" in kwargs or "engine" not in kwargs):
            kwargs["engine"] = "postgres"
            kwargs["dsn"] = request.getfixturevalue("postgres_database")
            kwargs["scope"] = kwargs.get("scope") or "demo:test"
        original(self, db_path, **kwargs)

    monkeypatch.setattr(AguilaV2Storage, "__init__", use_test_database)
