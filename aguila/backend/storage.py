"""Almacenamiento SQLite WAL para unidades, inspecciones, observaciones y outbox."""

from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from aguila.domain.models import (
    DeliveryStatus,
    ObservationRecord,
    ObservationStatus,
    UnitStatusSummary,
)


@dataclass(frozen=True)
class OutboxItem:
    """Trabajo pendiente de notificación al subcontratista."""

    outbox_id: int
    observation_id: str
    status: str
    attempts: int
    expires_at_epoch: float
    payload: ObservationRecord


class AguilaV2Storage:
    """Persistencia local ACID sobre SQLite en modo WAL."""

    def __init__(self, db_path: Path) -> None:
        """Inicializa la base de datos y crea el esquema si no existe."""
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Abre conexión SQLite con modo WAL y llaves foráneas activas."""
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        """Crea las tablas del dominio de forma idempotente."""
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS units (
                    unit_id TEXT PRIMARY KEY,
                    handover_status TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS unit_inspections (
                    inspection_id TEXT PRIMARY KEY,
                    unit_id TEXT NOT NULL,
                    room_code TEXT NOT NULL,
                    subcontractor_id TEXT NOT NULL,
                    inspected_at TEXT NOT NULL,
                    origin TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS observations (
                    observation_id TEXT PRIMARY KEY,
                    unit_id TEXT NOT NULL,
                    room_code TEXT NOT NULL,
                    step_code TEXT NOT NULL,
                    specialty TEXT NOT NULL,
                    subcontractor_id TEXT NOT NULL,
                    contract_code TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    closed_at TEXT,
                    delivery_status TEXT NOT NULL,
                    origin TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS notification_outbox (
                    outbox_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    observation_id TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    created_at_iso TEXT NOT NULL,
                    expires_at_epoch REAL NOT NULL,
                    provider_message_id TEXT,
                    last_error TEXT,
                    latency_ms REAL,
                    FOREIGN KEY (observation_id) REFERENCES observations(observation_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS drone_roadmap_audits (
                    audit_id TEXT PRIMARY KEY,
                    stage TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def _recompute_unit_status(self, conn: sqlite3.Connection, unit_id: str) -> None:
        """Actualiza estado de entrega según observaciones críticas abiertas."""
        row = conn.execute(
            """
            SELECT COUNT(*) AS open_crit
            FROM observations
            WHERE unit_id = ? AND status != 'VERIFIED_CLOSED' AND severity = 'CRITICAL'
            """,
            (unit_id,),
        ).fetchone()
        open_crit = int(row["open_crit"]) if row is not None else 0
        handover = "BLOCKED_FOR_HANDOVER" if open_crit > 0 else "READY_FOR_HANDOVER"
        now_iso = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT INTO units (unit_id, handover_status, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(unit_id) DO UPDATE SET
                handover_status = excluded.handover_status,
                updated_at = excluded.updated_at
            """,
            (unit_id, handover, now_iso),
        )

    def record_unit_inspection(
        self,
        inspection_id: str,
        unit_id: str,
        room_code: str,
        subcontractor_id: str,
        inspected_at: str,
        origin: str = "FIELD_INSPECTION",
    ) -> None:
        """Registra de forma idempotente una unidad inspeccionada por subcontratista."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO unit_inspections (
                    inspection_id, unit_id, room_code, subcontractor_id, inspected_at, origin
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (inspection_id, unit_id, room_code, subcontractor_id, inspected_at, origin),
            )
            self._recompute_unit_status(conn, unit_id)

    def insert_observation_atomic(
        self,
        record: ObservationRecord,
        outbox_ttl_s: float,
        enqueue_outbox: bool = True,
        now_epoch: float | None = None,
    ) -> tuple[ObservationRecord, bool]:
        """Inserta observación, actualiza estado de unidad y encola outbox atómicamente."""
        ts_epoch = now_epoch if now_epoch is not None else time.time()
        created_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT payload_json FROM observations WHERE observation_id = ?",
                (record.observation_id,),
            ).fetchone()
            if existing is not None:
                return ObservationRecord.model_validate_json(existing["payload_json"]), False

            conn.execute(
                """
                INSERT INTO observations (
                    observation_id, unit_id, room_code, step_code, specialty,
                    subcontractor_id, contract_code, severity, status,
                    created_at, closed_at, delivery_status, origin, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.observation_id,
                    record.unit_id,
                    record.room_code,
                    record.step_code,
                    record.specialty,
                    record.subcontractor_id,
                    record.contract_code,
                    record.severity,
                    record.status,
                    record.created_at,
                    record.closed_at,
                    record.delivery_status,
                    record.origin,
                    record.model_dump_json(),
                ),
            )
            if enqueue_outbox:
                conn.execute(
                    """
                    INSERT INTO notification_outbox (
                        observation_id, status, attempts, created_at_iso, expires_at_epoch
                    ) VALUES (?, 'PENDING', 0, ?, ?)
                    """,
                    (record.observation_id, created_iso, ts_epoch + outbox_ttl_s),
                )
            insp_id = f"insp_{record.subcontractor_id}_{record.unit_id}"
            conn.execute(
                """
                INSERT OR IGNORE INTO unit_inspections (
                    inspection_id, unit_id, room_code, subcontractor_id, inspected_at, origin
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    insp_id,
                    record.unit_id,
                    record.room_code,
                    record.subcontractor_id,
                    record.created_at,
                    record.origin,
                ),
            )
            self._recompute_unit_status(conn, record.unit_id)
            return record, True

    def get_observation(self, observation_id: str) -> ObservationRecord | None:
        """Recupera una observación por su identificador."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM observations WHERE observation_id = ?",
                (observation_id,),
            ).fetchone()
        return ObservationRecord.model_validate_json(row["payload_json"]) if row else None

    def list_observations(
        self,
        unit_id: str | None = None,
        subcontractor_id: str | None = None,
        status: ObservationStatus | None = None,
        include_seed: bool = True,
    ) -> list[ObservationRecord]:
        """Lista observaciones filtradas cronológicamente descendente."""
        clauses: list[str] = []
        params: list[object] = []
        if unit_id:
            clauses.append("unit_id = ?")
            params.append(unit_id)
        if subcontractor_id:
            clauses.append("subcontractor_id = ?")
            params.append(subcontractor_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if not include_seed:
            clauses.append("origin = 'FIELD_INSPECTION'")
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT payload_json FROM observations {where_sql} ORDER BY created_at DESC",
                tuple(params),
            ).fetchall()
        return [ObservationRecord.model_validate_json(row["payload_json"]) for row in rows]

    def update_observation_closure(
        self,
        observation_id: str,
        new_status: ObservationStatus,
        evidence_after_url: str,
        closure_note: str,
        closed_at: str | None,
    ) -> ObservationRecord | None:
        """Actualiza evidencia/estado de cierre y recalcula aptitud de la unidad."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM observations WHERE observation_id = ?",
                (observation_id,),
            ).fetchone()
            if row is None:
                return None
            rec = ObservationRecord.model_validate_json(row["payload_json"])
            updated = rec.model_copy(
                update={
                    "status": new_status,
                    "evidence_after_url": evidence_after_url,
                    "closure_note": closure_note,
                    "closed_at": closed_at,
                }
            )
            conn.execute(
                """
                UPDATE observations
                SET status = ?, closed_at = ?, payload_json = ?
                WHERE observation_id = ?
                """,
                (new_status, closed_at, updated.model_dump_json(), observation_id),
            )
            self._recompute_unit_status(conn, updated.unit_id)
            return updated

    def list_pending_outbox(self) -> list[OutboxItem]:
        """Obtiene trabajos pendientes en la cola persistente SQLite."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT o.outbox_id, o.observation_id, o.status, o.attempts,
                       o.expires_at_epoch, obs.payload_json
                FROM notification_outbox o
                JOIN observations obs ON obs.observation_id = o.observation_id
                WHERE o.status IN ('PENDING', 'DELIVERY_FAILED')
                ORDER BY o.outbox_id ASC
                """
            ).fetchall()
        return [
            OutboxItem(
                outbox_id=row["outbox_id"],
                observation_id=row["observation_id"],
                status=row["status"],
                attempts=row["attempts"],
                expires_at_epoch=row["expires_at_epoch"],
                payload=ObservationRecord.model_validate_json(row["payload_json"]),
            )
            for row in rows
        ]

    def update_outbox_result(
        self,
        observation_id: str,
        outbox_status: str,
        delivery_status: DeliveryStatus,
        provider_message_id: str | None = None,
        last_error: str | None = None,
        latency_ms: float | None = None,
    ) -> ObservationRecord | None:
        """Actualiza atómicamente el resultado del despacho en outbox y observación."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM observations WHERE observation_id = ?",
                (observation_id,),
            ).fetchone()
            if row is None:
                return None
            rec = ObservationRecord.model_validate_json(row["payload_json"]).model_copy(
                update={"delivery_status": delivery_status}
            )
            conn.execute(
                """
                UPDATE notification_outbox
                SET status = ?,
                    attempts = attempts + 1,
                    provider_message_id = COALESCE(?, provider_message_id),
                    last_error = ?,
                    latency_ms = COALESCE(?, latency_ms)
                WHERE observation_id = ?
                """,
                (outbox_status, provider_message_id, last_error, latency_ms, observation_id),
            )
            conn.execute(
                """
                UPDATE observations
                SET delivery_status = ?, payload_json = ?
                WHERE observation_id = ?
                """,
                (delivery_status, rec.model_dump_json(), observation_id),
            )
            return rec

    def outbox_depth(self) -> dict[str, int]:
        """Cuenta trabajos del outbox por estado."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM notification_outbox GROUP BY status"
            ).fetchall()
        return {row["status"]: int(row["cnt"]) for row in rows}

    def list_inspected_units_by_subcontractor(self) -> dict[str, set[str]]:
        """Agrupa unidades únicas inspeccionadas por ``subcontractor_id``."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT subcontractor_id, unit_id FROM unit_inspections"
            ).fetchall()
        grouped: dict[str, set[str]] = {}
        for row in rows:
            grouped.setdefault(row["subcontractor_id"], set()).add(row["unit_id"])
        return grouped

    def list_unit_summaries(self, unit_filter: str | None = None) -> list[UnitStatusSummary]:
        """Retorna resumen de aptitud para entrega por unidad."""
        with self._connect() as conn:
            if unit_filter:
                unit_rows = conn.execute(
                    "SELECT unit_id, handover_status FROM units WHERE unit_id = ?",
                    (unit_filter,),
                ).fetchall()
            else:
                unit_rows = conn.execute(
                    "SELECT unit_id, handover_status FROM units ORDER BY unit_id ASC"
                ).fetchall()
            summaries: list[UnitStatusSummary] = []
            for u in unit_rows:
                uid = u["unit_id"]
                obs_rows = conn.execute(
                    "SELECT observation_id, severity, status FROM observations WHERE unit_id = ?",
                    (uid,),
                ).fetchall()
                open_obs = [r for r in obs_rows if r["status"] != "VERIFIED_CLOSED"]
                open_crit = [r for r in open_obs if r["severity"] == "CRITICAL"]
                summaries.append(
                    UnitStatusSummary(
                        unit_id=uid,
                        handover_status=u["handover_status"],
                        total_observations=len(obs_rows),
                        open_observations=len(open_obs),
                        open_critical_observations=len(open_crit),
                        blocking_observation_ids=[r["observation_id"] for r in open_crit],
                    )
                )
        return summaries

    def seed_from_fixture(self, fixture_path: Path) -> tuple[int, int]:
        """Carga ``seed_inspections.json`` de manera idempotente."""
        if not fixture_path.exists():
            return 0, 0
        raw = json.loads(fixture_path.read_text(encoding="utf-8"))
        insp_count = 0
        obs_count = 0
        for item in raw.get("unit_inspections", []):
            self.record_unit_inspection(
                inspection_id=item["inspection_id"],
                unit_id=item["unit_id"],
                room_code=item["room_code"],
                subcontractor_id=item["subcontractor_id"],
                inspected_at=item["inspected_at"],
                origin=item.get("origin", "SEED_SYNTHETIC"),
            )
            insp_count += 1
        for item in raw.get("observations", []):
            rec = ObservationRecord.model_validate(item)
            _, created = self.insert_observation_atomic(
                record=rec,
                outbox_ttl_s=0.0,
                enqueue_outbox=False,
            )
            if created:
                obs_count += 1
        return insp_count, obs_count
