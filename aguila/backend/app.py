"""Aplicación FastAPI de Águila 2.0 (Inspección de Terminaciones + Contratos)."""

from __future__ import annotations

import asyncio
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from aguila.backend.notifier import (
    NotificationChannel,
    OutboxDispatcher,
    SimulatedTelegramChannel,
)
from aguila.backend.reporting import ReceptionReportBuilder
from aguila.backend.storage import AguilaV2Storage
from aguila.domain.acoustic import analyze_ceramic_tap_wav
from aguila.domain.analyzer import DeterministicOfflineAnalyzer, VlmAnalyzer
from aguila.domain.evidence import EvidenceVault, evaluate_photo_quality
from aguila.domain.loaders import (
    find_step,
    load_inspection_protocols,
    load_subcontractor_contracts,
    match_contract_for_specialty,
)
from aguila.domain.models import (
    AcousticClassification,
    ContractsConfig,
    InspectionProtocolsConfig,
    ObservationRecord,
    ObservationStatus,
)
from aguila.domain.scoring import SubcontractorReliabilityScorer

SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,100}$")


@dataclass(frozen=True)
class AppSettings:
    """Configuración inyectable de Águila 2.0."""

    db_path: Path = Path("data/aguila_v2.db")
    evidence_dir: Path = Path("data/evidence")
    protocols_path: Path = Path("config/inspection_protocols.yaml")
    contracts_path: Path = Path("config/subcontractor_contracts.yaml")
    seed_fixture_path: Path = Path("data/fixtures/seed_inspections.json")
    offline_mode: bool = True
    seed_on_startup: bool = True

    @classmethod
    def from_env(cls) -> "AppSettings":
        """Carga rutas y modo offline desde entorno sin secretos."""
        return cls(
            db_path=Path(os.getenv("AGUILA_DB_PATH", "data/aguila_v2.db")),
            evidence_dir=Path(os.getenv("AGUILA_EVIDENCE_DIR", "data/evidence")),
            protocols_path=Path(
                os.getenv("AGUILA_PROTOCOLS_PATH", "config/inspection_protocols.yaml")
            ),
            contracts_path=Path(
                os.getenv("AGUILA_CONTRACTS_PATH", "config/subcontractor_contracts.yaml")
            ),
            seed_fixture_path=Path(
                os.getenv("AGUILA_SEED_FIXTURE_PATH", "data/fixtures/seed_inspections.json")
            ),
            offline_mode=os.getenv("AGUILA_OFFLINE_MODE", "true").lower() == "true",
            seed_on_startup=True,
        )


class _WebSocketHub:
    """Broadcast no bloqueante para actualizaciones en vivo del dashboard."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    async def broadcast(self, message: dict[str, Any]) -> None:
        stale: list[WebSocket] = []
        raw = json.dumps(message, ensure_ascii=False)
        for ws in list(self._clients):
            try:
                await asyncio.wait_for(ws.send_text(raw), timeout=0.5)
            except Exception:  # noqa: BLE001 — un cliente lento nunca bloquea
                stale.append(ws)
        for ws in stale:
            self._clients.discard(ws)


class ReceptionReportRequest(BaseModel):
    """Filtro opcional para generación de acta de recepción."""

    unit_id: str | None = None


def create_app(
    settings: AppSettings | None = None,
    notification_channel: NotificationChannel | None = None,
    analyzer: VlmAnalyzer | None = None,
) -> FastAPI:
    """Construye la aplicación FastAPI modular de Águila 2.0."""
    cfg = settings or AppSettings.from_env()
    proto_res = load_inspection_protocols(cfg.protocols_path)
    contracts_res = load_subcontractor_contracts(cfg.contracts_path)

    protocols: InspectionProtocolsConfig | None = proto_res.value
    contracts: ContractsConfig | None = contracts_res.value

    max_snapshot = protocols.globals.max_snapshot_bytes if protocols else 153_600
    storage = AguilaV2Storage(cfg.db_path)
    vault = EvidenceVault(cfg.evidence_dir, max_bytes=max_snapshot)

    if cfg.seed_on_startup:
        storage.seed_from_fixture(cfg.seed_fixture_path)

    channel: NotificationChannel = notification_channel or SimulatedTelegramChannel(
        mode="offline" if cfg.offline_mode else "ok"
    )
    dispatcher = OutboxDispatcher(
        storage=storage,
        channel=channel,
        offline_mode=cfg.offline_mode,
    )
    vlm_analyzer: VlmAnalyzer = analyzer or DeterministicOfflineAnalyzer()
    scorer = SubcontractorReliabilityScorer()
    hub = _WebSocketHub()

    app = FastAPI(title="Águila 2.0 API Core", version="2.0.0")
    app.state.settings = cfg
    app.state.storage = storage
    app.state.dispatcher = dispatcher
    app.state.vault = vault

    def _require_configs() -> tuple[InspectionProtocolsConfig, ContractsConfig]:
        if not proto_res.is_valid or protocols is None:
            raise HTTPException(status_code=503, detail=f"Protocolos inválidos: {proto_res.errors}")
        if not contracts_res.is_valid or contracts is None:
            raise HTTPException(status_code=503, detail=f"Contratos inválidos: {contracts_res.errors}")
        return protocols, contracts

    @app.get("/api/v1/health")
    async def health() -> dict[str, Any]:
        """Estado del servicio, versiones cargadas, modo offline y outbox."""
        ok = proto_res.is_valid and contracts_res.is_valid
        return {
            "status": "ok" if ok else "degraded",
            "version": "2.0.0",
            "protocol_version": protocols.protocol_version if protocols else "INVALID",
            "contracts_version": contracts.contracts_version if contracts else "INVALID",
            "config_errors": proto_res.errors + contracts_res.errors,
            "external_network": "OFFLINE" if dispatcher.offline_mode else "ONLINE_SIMULATED",
            "vlm_mode": "OFFLINE_DETERMINISTIC",
            "outbox_depth": storage.outbox_depth(),
        }

    @app.get("/api/v1/protocols")
    async def get_protocols() -> dict[str, Any]:
        """Retorna protocolos guiados CChC por recinto."""
        proto, _ = _require_configs()
        return proto.model_dump()

    @app.get("/api/v1/contracts")
    async def get_contracts() -> dict[str, Any]:
        """Retorna contratos activos de subcontratistas."""
        _, cont = _require_configs()
        return cont.model_dump()

    @app.post("/api/v1/inspections/analyze-tap")
    async def analyze_tap(audio: UploadFile = File(...)) -> dict[str, Any]:
        """Analiza audio WAV PCM 16-bit del golpe en cerámica mediante FFT."""
        data = await audio.read()
        try:
            result = analyze_ceramic_tap_wav(data)
        except Exception as exc:  # noqa: BLE001 — validación explícita de formato
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return result.model_dump()

    @app.post("/api/v1/observations")
    async def create_observation(
        observation_id: str = Form(...),
        unit_id: str = Form(...),
        room_code: str = Form(...),
        step_code: str = Form(...),
        inspector_note: str = Form(default=""),
        acoustic_classification: AcousticClassification | None = Form(default=None),
        photo: UploadFile | None = File(default=None),
    ) -> JSONResponse:
        """Registra observación desde celular, cruza contrato y notifica."""
        proto, cont = _require_configs()
        if not SAFE_ID_RE.match(observation_id):
            raise HTTPException(status_code=422, detail="observation_id inválido.")

        step = find_step(proto, room_code, step_code)
        if step is None:
            raise HTTPException(
                status_code=422,
                detail=f"Paso '{step_code}' no existe en recinto '{room_code}'.",
            )
        contract = match_contract_for_specialty(cont, step.specialty)
        if contract is None:
            raise HTTPException(
                status_code=422,
                detail=f"Sin contrato activo para especialidad '{step.specialty}'.",
            )

        photo_quality = None
        evidence_before_url = ""
        if photo is not None:
            raw_photo = await photo.read()
            try:
                photo_quality = evaluate_photo_quality(
                    raw_photo,
                    min_sharpness=proto.globals.min_sharpness_laplacian,
                    min_brightness=proto.globals.min_brightness,
                    max_brightness=proto.globals.max_brightness,
                )
                saved = vault.save_jpeg(f"{observation_id}_before", raw_photo)
                evidence_before_url = saved.relative_url
            except Exception as exc:  # noqa: BLE001 — valida imagen y tamaño
                raise HTTPException(status_code=422, detail=f"Foto inválida: {exc}") from exc

        evaluation = vlm_analyzer.evaluate_finding(
            step=step,
            inspector_note=inspector_note,
            acoustic_classification=acoustic_classification,
            photo_quality=photo_quality,
        )
        now_iso = datetime.now(timezone.utc).isoformat()
        obs = ObservationRecord(
            observation_id=observation_id,
            unit_id=unit_id.strip().upper(),
            room_code=room_code,
            step_code=step_code,
            specialty=step.specialty,
            subcontractor_id=contract.subcontractor_id,
            contract_code=contract.contract_code,
            clause_ref=contract.clause_ref,
            sla_hours=contract.sla_hours,
            severity=step.severity,
            status="OPEN",
            summary=evaluation.summary,
            recommended_action=step.remediation_template,
            evidence_before_url=evidence_before_url,
            acoustic_classification=acoustic_classification,
            inspector_note=inspector_note,
            created_at=now_iso,
            delivery_status="PENDING_DISPATCH",
            origin="FIELD_INSPECTION",
        )

        stored, created = storage.insert_observation_atomic(
            record=obs,
            outbox_ttl_s=proto.globals.outbox_ttl_s,
            enqueue_outbox=True,
        )
        if created:
            pending = [
                i for i in storage.list_pending_outbox() if i.observation_id == observation_id
            ]
            if pending:
                dispatcher.dispatch_item(pending[0])
            stored = storage.get_observation(observation_id) or stored
            await hub.broadcast(
                {
                    "type": "observation.created",
                    "observation": stored.model_dump(),
                }
            )

        unit_summary = storage.list_unit_summaries(unit_filter=stored.unit_id)
        handover = unit_summary[0].handover_status if unit_summary else "READY_FOR_HANDOVER"
        return JSONResponse(
            status_code=201 if created else 200,
            content={
                "created": created,
                "unit_handover_status": handover,
                "photo_quality": photo_quality.model_dump() if photo_quality else None,
                "vlm_evaluation": evaluation.model_dump(),
                "observation": stored.model_dump(),
            },
        )

    @app.get("/api/v1/observations")
    async def list_observations(
        unit_id: str | None = Query(default=None),
        subcontractor_id: str | None = Query(default=None),
        status: ObservationStatus | None = Query(default=None),
        include_seed: bool = Query(default=True),
    ) -> dict[str, Any]:
        """Lista observaciones de inspección filtrables."""
        items = storage.list_observations(
            unit_id=unit_id,
            subcontractor_id=subcontractor_id,
            status=status,
            include_seed=include_seed,
        )
        return {"count": len(items), "observations": [i.model_dump() for i in items]}

    @app.post("/api/v1/observations/{observation_id}/close")
    async def close_observation(
        observation_id: str,
        closure_note: str = Form(default=""),
        photo: UploadFile = File(...),
    ) -> dict[str, Any]:
        """Verifica evidencia de cierre (antes/después) y libera la unidad."""
        proto, _ = _require_configs()
        existing = storage.get_observation(observation_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="Observación no encontrada.")

        raw_photo = await photo.read()
        try:
            quality = evaluate_photo_quality(
                raw_photo,
                min_sharpness=proto.globals.min_sharpness_laplacian,
                min_brightness=proto.globals.min_brightness,
                max_brightness=proto.globals.max_brightness,
            )
            saved = vault.save_jpeg(f"{observation_id}_after", raw_photo)
        except Exception as exc:  # noqa: BLE001 — valida foto de cierre
            raise HTTPException(status_code=422, detail=f"Foto de cierre inválida: {exc}") from exc

        verification = vlm_analyzer.verify_closure(
            closure_note=closure_note,
            photo_quality=quality,
            has_before_photo=bool(existing.evidence_before_url),
        )
        new_status: ObservationStatus = (
            "VERIFIED_CLOSED" if verification.approved else "REJECTED_CLOSURE"
        )
        closed_at = datetime.now(timezone.utc).isoformat() if verification.approved else None
        updated = storage.update_observation_closure(
            observation_id=observation_id,
            new_status=new_status,
            evidence_after_url=saved.relative_url,
            closure_note=closure_note,
            closed_at=closed_at,
        )
        assert updated is not None
        unit_summary = storage.list_unit_summaries(unit_filter=updated.unit_id)
        handover = unit_summary[0].handover_status if unit_summary else "READY_FOR_HANDOVER"
        await hub.broadcast(
            {
                "type": "observation.updated",
                "observation": updated.model_dump(),
                "unit_handover_status": handover,
            }
        )
        return {
            "verification": verification.model_dump(),
            "photo_quality": quality.model_dump(),
            "unit_handover_status": handover,
            "observation": updated.model_dump(),
        }

    @app.get("/api/v1/evidence/{file_id}.jpg")
    async def get_evidence(file_id: str) -> FileResponse:
        """Sirve únicamente evidencia JPEG dentro del directorio autorizado."""
        try:
            target = vault.resolve_safe_path(file_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not target.exists():
            raise HTTPException(status_code=404, detail="Evidencia no encontrada.")
        return FileResponse(path=target, media_type="image/jpeg")

    @app.get("/api/v1/units")
    async def list_units() -> dict[str, Any]:
        """Retorna el estado de entrega de todas las unidades."""
        units = storage.list_unit_summaries()
        return {"count": len(units), "units": [u.model_dump() for u in units]}

    @app.get("/api/v1/subcontractors/scorecard")
    async def get_scorecards() -> dict[str, Any]:
        """Retorna el índice auditable de recontratación con nivel de certeza N."""
        _, cont = _require_configs()
        all_obs = storage.list_observations(include_seed=True)
        grouped = storage.list_inspected_units_by_subcontractor()
        cards = [
            scorer.evaluate(
                contract=contract,
                inspected_units=grouped.get(contract.subcontractor_id, set()),
                observations=all_obs,
            )
            for contract in cont.contracts
        ]
        return {
            "contracts_version": cont.contracts_version,
            "scorecards": [c.model_dump() for c in cards],
        }

    @app.post("/api/v1/reports/reception")
    async def create_reception_report(
        body: ReceptionReportRequest | None = None,
    ) -> dict[str, Any]:
        """Genera el acta consolidada de recepción, retenciones y ranking."""
        proto, cont = _require_configs()
        req = body or ReceptionReportRequest()
        builder = ReceptionReportBuilder(storage=storage, protocols=proto, contracts=cont)
        return builder.build(unit_filter=req.unit_id).model_dump()

    @app.websocket("/ws/live")
    async def websocket_live(ws: WebSocket) -> None:
        """Canal WebSocket no bloqueante para actualizaciones en tiempo real."""
        await hub.connect(ws)
        try:
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            hub.disconnect(ws)

    return app
