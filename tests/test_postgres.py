from concurrent.futures import ThreadPoolExecutor

import pytest

from aguila.backend.app import AppSettings, create_app
from aguila.backend.storage import AguilaV2Storage


def test_invalid_engine_and_missing_url(tmp_path, monkeypatch):
    monkeypatch.setenv("AGUILA_DB_ENGINE", "postgres")
    monkeypatch.delenv("AGUILA_DATABASE_URL", raising=False)
    cfg = AppSettings.from_env()
    assert cfg.db_engine == "postgres"
    with pytest.raises(ValueError, match="AGUILA_DATABASE_URL"):
        create_app(cfg)
    with pytest.raises(ValueError, match="AGUILA_DB_ENGINE"):
        AguilaV2Storage(tmp_path / "unused.db", engine="typo")


def test_postgres_isolation_rollback_and_retries(tmp_path, postgres_database):
    path = tmp_path / "unused.db"

    def open_db(scope):
        return AguilaV2Storage(path, engine="postgres", dsn=postgres_database, scope=scope)

    store = open_db("demo:A")
    for scope in ("site:A", "demo:B"):
        with pytest.raises(ValueError, match="otra obra"):
            open_db(scope)
    with pytest.raises(RuntimeError):
        with store._connect() as conn:
            conn.execute("INSERT INTO units VALUES (?, ?, ?)", ("405", "READY_FOR_HANDOVER", "t"))
            raise RuntimeError("interrupción")
    assert not store.list_unit_summaries()

    def record(_):
        store.record_unit_inspection("id1", "405", "BANO", "SUB01", "2026-12-19")

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(record, range(8)))
    assert open_db("demo:A").list_inspected_units_by_subcontractor() == {"SUB01": {"405"}}
    assert not path.exists()


def test_copy_synthetic_sqlite(tmp_path, postgres_database):
    from pathlib import Path
    from scripts.migrate_sqlite import migrate

    source = tmp_path / "demo.db"
    local = AguilaV2Storage(source, engine="sqlite")
    local.seed_from_fixture(Path("data/fixtures/seed_inspections.json"))
    counts = migrate(source, postgres_database, "demo:copy")
    assert counts["unit_inspections"] >= 50
    assert counts["observations"] > 0
    copied = AguilaV2Storage(source, engine="postgres", dsn=postgres_database, scope="demo:copy")
    assert copied.list_inspected_units_by_subcontractor() == local.list_inspected_units_by_subcontractor()
    assert {o.observation_id: o for o in copied.list_observations()} == {
        o.observation_id: o for o in local.list_observations()
    }
    with pytest.raises(ValueError, match="no vacío"):
        migrate(source, postgres_database, "demo:copy")
