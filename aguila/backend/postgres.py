"""Adaptador PostgreSQL para la API privada de almacenamiento de Águila."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator, Sequence

import psycopg
from psycopg.rows import dict_row


class PostgresConnection:
    """Las consultas del repositorio usan ? exclusivamente como marcador de valor."""

    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def execute(self, query: str, params: Sequence[object] = ()):
        # Los valores nunca se interpolan en el texto SQL.
        return self._conn.execute(query.replace("?", "%s"), params)


class PostgresBackend:
    """Una base privada por obra. La primera apertura vincula el despliegue."""

    def __init__(self, dsn: str, scope: str) -> None:
        if not dsn.strip() or not scope:
            raise ValueError("PostgreSQL requiere AGUILA_DATABASE_URL y ámbito de obra")
        self._dsn = dsn
        self._scope = scope
        with self.connect(initialize=True):
            pass

    @contextmanager
    def connect(self, *, initialize: bool = False, read_only: bool = False) -> Iterator[PostgresConnection]:
        with psycopg.connect(
            self._dsn, row_factory=dict_row, connect_timeout=5, prepare_threshold=None
        ) as conn:
            if read_only:
                conn.execute("SET TRANSACTION READ ONLY")
            conn.execute("SET LOCAL search_path = pg_catalog, aguila, pg_temp")
            conn.execute("SET LOCAL lock_timeout = '10s'")
            if initialize:
                conn.execute(
                    "INSERT INTO aguila.deployment (scope) VALUES (%s) ON CONFLICT DO NOTHING",
                    (self._scope,),
                )
            # Conserva un solo escritor por obra para las operaciones de lectura y
            # actualización (versionado, reintentos, cierre). Los lectores no bloquean.
            row = conn.execute(
                "SELECT scope FROM aguila.deployment" if read_only else
                "SELECT scope FROM aguila.deployment FOR UPDATE"
            ).fetchone()
            if not row or row["scope"] != self._scope:
                raise ValueError("La base PostgreSQL pertenece a otra obra o entorno")
            yield PostgresConnection(conn)
