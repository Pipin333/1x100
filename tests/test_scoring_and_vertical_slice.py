"""Pruebas de Scorecard contractual, corte vertical completo y outbox offline."""

from __future__ import annotations

import io
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from aguila.backend.app import AppSettings, create_app
from aguila.backend.notifier import OutboxDispatcher, SimulatedTelegramChannel
from aguila.backend.storage import AguilaV2Storage
from aguila.domain.loaders import load_subcontractor_contracts
from aguila.domain.models import ObservationRecord
from aguila.domain.scoring import SubcontractorReliabilityScorer

REPO_ROOT = Path(__file__).resolve().parents[1]


def _sharp_jpeg() -> bytes:
    img = Image.new("RGB", (320, 240), (150, 150, 150))
    draw = ImageDraw.Draw(img)
    for x in range(0, 320, 20):
        for y in range(0, 240, 20):
            draw.rectangle(
                [x, y, x + 20, y + 20],
                fill=(25, 25, 25) if ((x + y) // 20) % 2 == 0 else (235, 235, 235),
            )
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def _hollow_wav() -> bytes:
    sr = 16000
    t = np.arange(int(0.5 * sr)) / sr
    signal = 12000.0 * np.exp(-3.0 * t) * np.sin(2.0 * np.pi * 450.0 * t)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(signal.astype(np.int16).tobytes())
    return buf.getvalue()


def test_seed_scorecards_cover_all_certainty_profiles(tmp_path: Path) -> None:
    """Verifica N<5 insuficiente, N>=15 RECONTRATAR, MEDIA CON_CONDICIONES y NO_RECONTRATAR."""
    settings = AppSettings(
        development=True,
        db_path=tmp_path / "seed.db",
        evidence_dir=tmp_path / "evidence",
        protocols_path=REPO_ROOT / "config" / "inspection_protocols.yaml",
        contracts_path=REPO_ROOT / "config" / "subcontractor_contracts.yaml",
        seed_fixture_path=REPO_ROOT / "data" / "fixtures" / "seed_inspections.json",
        offline_mode=True,
        seed_on_startup=True,
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        data = client.get("/api/v1/subcontractors/scorecard").json()
    by_id = {c["subcontractor_id"]: c for c in data["scorecards"]}

    assert by_id["SUB-TERM-NORTE"]["certainty_level"] == "BAJA"
    assert by_id["SUB-TERM-NORTE"]["recommendation"] == "MUESTRA_INSUFICIENTE"

    assert by_id["SUB-GASFITERIA-ANDES"]["certainty_level"] == "MEDIA"
    assert by_id["SUB-GASFITERIA-ANDES"]["recommendation"] == "CON_CONDICIONES"

    assert by_id["SUB-ELECTRICA-PACIFICO"]["certainty_level"] == "ALTA"
    assert by_id["SUB-ELECTRICA-PACIFICO"]["recommendation"] == "RECONTRATAR"

    assert by_id["SUB-CERAMICAS-SUR"]["certainty_level"] == "ALTA"
    assert by_id["SUB-CERAMICAS-SUR"]["recommendation"] == "NO_RECONTRATAR"
    assert by_id["SUB-CERAMICAS-SUR"]["suggested_retention_clp"] > 0


def test_vertical_slice_tap_to_block_close_and_report(tmp_path: Path) -> None:
    """Corte vertical completo en DEPTO-402 desde audio hueco hasta cierre y acta."""
    settings = AppSettings(
        development=True,
        db_path=tmp_path / "slice.db",
        evidence_dir=tmp_path / "evidence",
        protocols_path=REPO_ROOT / "config" / "inspection_protocols.yaml",
        contracts_path=REPO_ROOT / "config" / "subcontractor_contracts.yaml",
        seed_fixture_path=REPO_ROOT / "data" / "fixtures" / "seed_inspections.json",
        offline_mode=False,
        seed_on_startup=True,
    )
    sim = SimulatedTelegramChannel(mode="ok")
    app = create_app(settings=settings, notification_channel=sim)
    sharp = _sharp_jpeg()

    with TestClient(app) as client:
        # 1. Salud y análisis acústico WAV hueco.
        assert client.get("/api/v1/health").status_code == 200
        tap = client.post(
            "/api/v1/inspections/analyze-tap",
            files={"audio": ("tap.wav", _hollow_wav(), "audio/wav")},
        )
        assert tap.status_code == 200
        assert tap.json()["classification"] == "HOLLOW_SUSPECTED"

        # 2. Registrar observación crítica en DEPTO-402 -> cruza CT-2026-014 Cláusula 4.2.
        obs_id = "obs_depto402_cer_01"
        r1 = client.post(
            "/api/v1/observations",
            data={
                "observation_id": obs_id,
                "unit_id": "DEPTO-402",
                "room_code": "BANO_PRINCIPAL",
                "step_code": "CERAMICA_ADHERENCIA",
                "inspector_note": "Dos palmetas suenan huecas junto a tina.",
                "acoustic_classification": "HOLLOW_SUSPECTED",
            },
            files={"photo": ("before.jpg", sharp, "image/jpeg")},
        )
        assert r1.status_code == 201
        b1 = r1.json()
        assert b1["unit_handover_status"] == "BLOCKED_FOR_HANDOVER"
        assert b1["observation"]["contract_code"] == "CT-2026-014"
        assert "4.2" in b1["observation"]["clause_ref"]
        assert b1["observation"]["delivery_status"] == "LOCAL_ONLY"

        # Idempotencia al reenviar mismo observation_id.
        r2 = client.post(
            "/api/v1/observations",
            data={
                "observation_id": obs_id,
                "unit_id": "DEPTO-402",
                "room_code": "BANO_PRINCIPAL",
                "step_code": "CERAMICA_ADHERENCIA",
            },
        )
        assert r2.status_code == 200
        assert r2.json()["created"] is False
        assert len(sim.sent_ids) == 1

        # Evidencia segura accesible y path traversal bloqueado.
        assert client.get(f"/api/v1/evidence/{obs_id}_before.jpg").status_code == 200
        assert client.get("/api/v1/evidence/..%2Fsecret.jpg").status_code in (400, 404)

        # 3. Adjuntar foto posterior nítida NO cierra automáticamente (Revisión 3).
        close_resp = client.post(
            f"/api/v1/observations/{obs_id}/close",
            data={"closure_note": "Palmetas reinstaladas y fraguadas."},
            files={"photo": ("after.jpg", sharp, "image/jpeg")},
        )
        assert close_resp.status_code == 200
        assert close_resp.json()["verification"]["approved"] is True
        assert close_resp.json()["auto_closed"] is False
        assert close_resp.json()["observation"]["status"] == "CLOSURE_SUBMITTED"
        assert close_resp.json()["observation"]["review_status"] == "CLOSURE_EVIDENCE_ATTACHED"
        assert close_resp.json()["unit_handover_status"] == "BLOCKED_FOR_HANDOVER"

        # 3b. Solo decisión humana autorizada cierra la observación y libera DEPTO-402.
        rev_resp = client.post(
            f"/api/v1/observations/{obs_id}/review",
            json={
                "decision": "APPROVE_CLOSE",
                "actor_id": "Jefa Calidad",
                "actor_role": "QUALITY_LEAD",
                "rationale": "Verificado visualmente antes/después conforme a CDT.",
            },
        )
        assert rev_resp.status_code == 200
        assert rev_resp.json()["observation"]["status"] == "VERIFIED_CLOSED"
        assert rev_resp.json()["observation"]["review_status"] == "CLOSED_BY_HUMAN"
        assert rev_resp.json()["unit_handover_status"] == "READY_FOR_HANDOVER"

        # 4. Acta consolidada de recepción incluye roadmap Fase 2 drones y retenciones.
        report = client.post("/api/v1/reports/reception", json={"unit_id": "DEPTO-402"})
        assert report.status_code == 200
        rep_body = report.json()
        assert rep_body["units"][0]["handover_status"] == "READY_FOR_HANDOVER"
        assert len(rep_body["phase_2_drone_roadmap"]) >= 2
        assert rep_body["total_suggested_retention_clp"] > 0


def test_offline_ttl_expiration_and_uncertain_delivery(tmp_path: Path) -> None:
    """Verifica EXPIRED_OFFLINE sin ráfaga al reconectar y DELIVERY_UNCERTAIN."""
    storage = AguilaV2Storage(tmp_path / "outbox.db")
    now_iso = datetime.now(timezone.utc).isoformat()
    now = time.time()

    def _obs(obs_id: str) -> ObservationRecord:
        return ObservationRecord(
            observation_id=obs_id,
            unit_id="DEPTO-501",
            room_code="BANO_PRINCIPAL",
            step_code="SELLO_SILICONA_TINA",
            specialty="GASFITERIA_SELLOS",
            subcontractor_id="SUB-GASFITERIA-ANDES",
            contract_code="CT-2026-019",
            clause_ref="Cláusula 5.1",
            sla_hours=24,
            severity="CRITICAL",
            status="OPEN",
            summary="Sello cortado.",
            recommended_action="Reaplicar sello.",
            created_at=now_iso,
            delivery_status="PENDING_DISPATCH",
        )

    storage.insert_observation_atomic(_obs("obs_exp_0001"), outbox_ttl_s=120.0, now_epoch=now)
    storage.insert_observation_atomic(
        _obs("obs_unc_0002"), outbox_ttl_s=120.0, now_epoch=now + 100.0
    )

    sim = SimulatedTelegramChannel(mode="timeout_uncertain")
    dispatcher = OutboxDispatcher(storage=storage, channel=sim, offline_mode=False)
    counts = dispatcher.flush_pending(now_epoch=now + 180.0)
    assert counts.get("EXPIRED_OFFLINE") == 1
    assert counts.get("DELIVERY_UNCERTAIN") == 1
    assert sim.sent_ids == []

    # Verificación directa de scorer con N=0.
    cont = load_subcontractor_contracts(REPO_ROOT / "config" / "subcontractor_contracts.yaml").value
    assert cont is not None
    card = SubcontractorReliabilityScorer().evaluate(cont.contracts[0], set(), [])
    assert card.certainty_level == "BAJA"
    assert card.recommendation == "MUESTRA_INSUFICIENTE"
