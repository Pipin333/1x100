"""Guion de la demo: un hallazgo en el piso de un baño, desde la inspección hasta el cierre.

Incluye el agente de soluciones: propone opciones, el encargado elige y se arma el plan.

Usa la foto real del piso de porcelanato en ``data/demo/bano/``. El sonido hueco es
simulado (WAV sintético) y así se declara en pantalla: la foto no muestra un defecto.

Uso:
    python scripts/demo_bano.py                     # en memoria, sin levantar servidor
    python scripts/demo_bano.py --url http://127.0.0.1:8000   # contra la API levantada
"""

from __future__ import annotations

import argparse
import io
import sys
import tempfile
import wave
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

DEMO_DIR = REPO_ROOT / "data" / "demo" / "bano"
FOTO_ANTES = DEMO_DIR / "antes_marcada.jpg"
FOTO_DESPUES = DEMO_DIR / "piso_bano_real.jpg"

# Piso 3 de la obra B de la Hack 2026 CChC (Condominio Parque Los Boldos, ficticio):
# sus terminaciones van en ruta crítica, así el agente muestra el impacto en el Gantt.
UNIT_ID = "DEPTO-302"
ROOM_CODE = "BANO_PRINCIPAL"
STEP_CODE = "CERAMICA_ADHERENCIA"
NOTA_INSPECTOR = "Palmeta de piso frente a los cubículos suena hueca al golpe."
NOTA_CIERRE = "Palmeta retirada, sustrato preparado, reinstalada y fraguada."


def golpe_hueco_wav() -> bytes:
    """WAV sintético de golpe con resonancia grave (simula una palmeta hueca)."""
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


@contextmanager
def _cliente(url: str | None) -> Iterator[Any]:
    """Cliente HTTP contra un servidor real o una app en memoria con BD temporal."""
    if url:
        import httpx

        with httpx.Client(base_url=url, timeout=10.0) as client:
            yield client
        return

    from fastapi.testclient import TestClient

    from aguila.backend.app import AppSettings, create_app

    with tempfile.TemporaryDirectory() as tmp:
        settings = AppSettings(
            development=True,
            demo_at=datetime.fromisoformat("2027-11-02T09:00:00-03:00"),
            db_path=Path(tmp) / "demo.db",
            evidence_dir=Path(tmp) / "evidence",
            protocols_path=REPO_ROOT / "config" / "inspection_protocols.yaml",
            contracts_path=REPO_ROOT / "config" / "subcontractor_contracts.yaml",
            seed_fixture_path=REPO_ROOT / "data" / "fixtures" / "seed_inspections.json",
            obra_path=REPO_ROOT / "config" / "obra_demo.yaml",
            offline_mode=True,
            seed_on_startup=True,
        )
        with TestClient(create_app(settings=settings)) as client:
            yield client


def _ok(resp: Any) -> dict[str, Any]:
    if resp.status_code >= 400:
        raise RuntimeError(f"{resp.request.method} {resp.request.url} -> {resp.status_code}: {resp.text}")
    return resp.json()


def run_demo(url: str | None = None, observation_id: str | None = None, verbose: bool = True) -> dict[str, Any]:
    """Ejecuta el flujo completo y retorna los hitos para pruebas o presentación."""
    say = print if verbose else (lambda *a, **k: None)
    obs_id = observation_id or f"obs_demo_bano_{datetime.now():%H%M%S}"

    with _cliente(url) as client:
        say("\n1) Hallazgo en terreno — baño principal de", UNIT_ID)
        tap = _ok(
            client.post(
                "/api/v1/inspections/analyze-tap",
                files={"audio": ("golpe.wav", golpe_hueco_wav(), "audio/wav")},
            )
        )
        say(f"   Golpe (audio SIMULADO): {tap['classification']} — {tap['guidance_message']}")

        r = client.post(
            "/api/v1/observations",
            data={
                "observation_id": obs_id,
                "unit_id": UNIT_ID,
                "room_code": ROOM_CODE,
                "step_code": STEP_CODE,
                "inspector_note": NOTA_INSPECTOR,
                "acoustic_classification": tap["classification"],
            },
            files={"photo": ("antes.jpg", FOTO_ANTES.read_bytes(), "image/jpeg")},
        )
        creado = _ok(r)
        obs = creado["observation"]
        say(f"   Foto antes: {FOTO_ANTES.relative_to(REPO_ROOT)} (calidad ok: {creado['photo_quality']['is_acceptable']})")

        say("\n2) Responsable y cláusula")
        say(f"   {obs['subcontractor_id']} — contrato {obs['contract_code']}")
        say(f"   {obs['clause_ref']}")

        creado_en = datetime.fromisoformat(obs["created_at"])
        plazo = creado_en + timedelta(hours=obs["sla_hours"])
        try:
            chile_tz: Any = ZoneInfo("America/Santiago")
        except ZoneInfoNotFoundError:
            chile_tz = timezone(timedelta(hours=-3))
        say("\n3) Plazo y bloqueo")
        say(f"   Plazo de corrección: {obs['sla_hours']} h (vence {plazo.astimezone(chile_tz):%d-%m-%Y %H:%M} hora de Chile)")
        say(f"   Unidad: {creado['unit_handover_status']} · aviso: {obs['delivery_status']}")

        say("\n3b) Agente de soluciones (estimados de referencia, datos de ejemplo)")
        propuesta = _ok(client.get(f"/api/v1/observations/{obs_id}/remediation/options"))["proposal"]
        for o in propuesta["opciones"]:
            marca = "★" if o["recomendada"] else "·"
            plazo_ok = {True: "en plazo", False: "fuera de plazo", None: "sin plazo"}[
                o["resumen"]["cumple_plazo_contractual"]
            ]
            say(f"   {marca} {o['titulo']} — ${o['resumen']['costo_total_clp']:,} · {plazo_ok}".replace(",", "."))
        say(f"   Recomendación: {propuesta['motivo_recomendacion']}")
        obra = propuesta.get("contexto_obra")
        if obra:
            say(f"   Obra (ficticia, Hack CChC): {obra['impacto']}")
            for imp in obra["impactos"]:
                say(f"     - {imp['texto']}")
        eleccion = _ok(
            client.post(
                f"/api/v1/observations/{obs_id}/remediation/plan",
                headers={"X-Actor-Role": "SITE_MANAGER"},
                json={
                    "option_id": propuesta["recomendacion_id"],
                    "actor_id": "Rodrigo Morales (Jefe de Terreno)",
                    "actor_role": "SITE_MANAGER",
                    "rationale": "Elegida por el encargado en la demo.",
                },
            )
        )["decision"]
        plan = eleccion["plan"]
        say(f"   Elegida por persona: {plan['titulo']}")
        say(f"   Recursos: {len(plan['recursos']['humanos'])} humanos, {len(plan['recursos']['tecnicos'])} técnicos, "
            f"{len(plan['recursos']['infraestructura'])} de infraestructura")
        say(f"   Presupuesto estimado: ${plan['presupuesto']['total_clp']:,}".replace(",", "."))
        say(f"   Programación: {len(plan['programacion']['tareas'])} tareas, término {plan['programacion']['termino']}")
        if plan["programacion"]["alerta"]:
            say(f"   Alerta: {plan['programacion']['alerta']}")

        say("\n4a) Evidencia de cierre (foto antes/después — no cierra sola)")
        evidencia_cierre = _ok(
            client.post(
                f"/api/v1/observations/{obs_id}/close",
                data={"closure_note": NOTA_CIERRE},
                files={"photo": ("despues.jpg", FOTO_DESPUES.read_bytes(), "image/jpeg")},
            )
        )
        say(
            f"   {evidencia_cierre['observation']['status']} "
            f"({evidencia_cierre['observation']['review_status']}) — "
            f"{evidencia_cierre['verification']['notes']}"
        )
        say(f"   Unidad tras foto posterior: {evidencia_cierre['unit_handover_status']}")

        say("\n4b) Decisión humana autorizada del encargado de obra")
        cierre = _ok(
            client.post(
                f"/api/v1/observations/{obs_id}/review",
                headers={"X-Actor-Role": "SITE_MANAGER"},
                json={
                    "decision": "APPROVE_CLOSE",
                    "actor_id": "Rodrigo Morales (Jefe de Terreno)",
                    "actor_role": "SITE_MANAGER",
                    "rationale": "Evidencia antes/después revisada conforme a Manual CDT.",
                },
            )
        )
        say(
            f"   {cierre['observation']['status']} "
            f"({cierre['observation']['review_status']})"
        )
        say(f"   Unidad: {cierre['unit_handover_status']}")

        say("\n5) Índice del subcontratista")
        cards = _ok(client.get("/api/v1/subcontractors/scorecard"))["scorecards"]
        card = next(c for c in cards if c["subcontractor_id"] == obs["subcontractor_id"])
        say(
            f"   {card['company_name']}: score {card['score']} · N={card['sample_size_n']} "
            f"· certeza {card['certainty_level']} · {card['recommendation']}"
        )
        say("\nDatos de la demo: foto real del piso; sonido hueco, unidad e historial son simulados.")

    return {
        "tap": tap,
        "created": creado,
        "deadline": plazo.isoformat(),
        "proposal": propuesta,
        "remediation": eleccion,
        "closure_evidence": evidencia_cierre,
        "closure": cierre,
        "scorecard": card,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="URL de la API levantada (por defecto, app en memoria).")
    args = parser.parse_args()
    run_demo(url=args.url)


if __name__ == "__main__":
    main()
