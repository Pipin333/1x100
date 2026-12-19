"""Copia de una base SQLite a una base PostgreSQL vacía, con la API detenida."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import psycopg
from psycopg import sql

from aguila.backend.app import AppSettings

# Padres antes que hijos. Se excluyen las auditorías de drones de fase 2.
TABLES = (
    "units", "unit_inspections", "site_assignments", "inspection_sessions",
    "scope_changes", "control_instances", "control_attempts", "evidence_blobs",
    "observations", "inspection_reports", "report_requests", "idempotency_ops",
    "notification_outbox",
)


def migrate(source: Path, dsn: str, scope: str) -> dict[str, int]:
    if not dsn.strip() or not scope:
        raise ValueError("Se requiere destino y ámbito explícitos")
    counts = {}
    uri = source.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as old, psycopg.connect(dsn) as new:
        old.execute("BEGIN")
        if old.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("SQLite contiene referencias huérfanas")
        if old.execute("SELECT 1 FROM drone_roadmap_audits LIMIT 1").fetchone():
            raise ValueError("Existen auditorías de drones fuera del alcance de esta migración")
        new.execute("SET LOCAL lock_timeout = '10s'")
        new.execute("INSERT INTO aguila.deployment(scope) VALUES (%s) ON CONFLICT DO NOTHING", (scope,))
        if new.execute("SELECT scope FROM aguila.deployment FOR UPDATE").fetchone()[0] != scope:
            raise ValueError("Destino asociado a otra obra o entorno")
        for name in TABLES:
            table = sql.Identifier("aguila", name)
            if new.execute(sql.SQL("SELECT 1 FROM {} LIMIT 1").format(table)).fetchone():
                raise ValueError(f"Destino no vacío en {name}")
            rows = old.execute(f"SELECT * FROM {name}")
            columns = sql.SQL(", ").join(sql.Identifier(c[0]) for c in rows.description)
            count = 0
            with new.cursor().copy(sql.SQL("COPY {} ({}) FROM STDIN").format(table, columns)) as copy:
                for row in rows:
                    copy.write_row(row)
                    count += 1
            if new.execute(sql.SQL("SELECT count(*) FROM {}").format(table)).fetchone()[0] != count:
                raise ValueError(f"Conteo distinto en {name}")
            counts[name] = count
        new.execute("""SELECT setval(pg_get_serial_sequence('aguila.notification_outbox','outbox_id'),
                       COALESCE(MAX(outbox_id), 1), MAX(outbox_id) IS NOT NULL)
                       FROM aguila.notification_outbox""")
    return counts


if __name__ == "__main__":
    import hashlib

    cfg = AppSettings.from_env()
    if cfg.db_engine != "postgres":
        raise SystemExit("Configura AGUILA_DB_ENGINE=postgres y AGUILA_DATABASE_URL")
    source = cfg.db_path
    if not cfg.development:
        source = source.parent / "sites" / hashlib.sha256(cfg.site_id.encode()).hexdigest() / source.name
    print(migrate(source, cfg.database_url, ("demo:" if cfg.development else "site:") + cfg.site_id))
