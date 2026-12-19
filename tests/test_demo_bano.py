"""La muestra del baño para la demo recorre el flujo completo hasta el cierre."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from demo_bano import run_demo  # noqa: E402


def test_demo_bano_flujo_completo() -> None:
    res = run_demo(observation_id="obs_demo_bano_test", verbose=False)
    assert res["tap"]["classification"] == "HOLLOW_SUSPECTED"
    assert res["created"]["photo_quality"]["is_acceptable"] is True
    assert res["created"]["unit_handover_status"] == "BLOCKED_FOR_HANDOVER"
    assert res["created"]["observation"]["contract_code"] == "CT-2026-014"
    assert res["closure"]["observation"]["status"] == "VERIFIED_CLOSED"
    assert res["closure"]["unit_handover_status"] == "READY_FOR_HANDOVER"


def test_demo_bano_usa_gantt_de_la_obra() -> None:
    res = run_demo(observation_id="obs_demo_bano_obra", verbose=False)
    obra = res["proposal"]["contexto_obra"]
    assert obra["obra"] == "Condominio Parque Los Boldos"
    assert obra["actividad"]["edt"] == "4.3.5"
    assert obra["actividad"]["ruta_critica"] is True
    assert "ruta crítica" in res["proposal"]["motivo_recomendacion"]
    assert res["remediation"]["plan"]["contexto_obra"]["piso"] == 3
    plan = res["remediation"]["plan"]
    assert obra["unidad"] == "DEPTO-302"
    assert obra["actividad"]["holgura_dh"] == 0
    assert plan["presupuesto"]["total_clp"] == 171741
    assert plan["programacion"]["termino"] == "2027-11-04T08:30-03:00"
    assert plan["programacion"]["holgura_horas"] == 0.5
