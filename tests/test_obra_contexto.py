"""Cruce de hallazgos con el Gantt y el presupuesto de la obra de la demo (ficticia)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from aguila.domain.models import ObservationRecord
from aguila.domain.obra_contexto import ObraContexto, load_obra, piso_de_unidad
from aguila.domain.remediation import RemediationPlanner, load_playbooks

REPO = Path(__file__).resolve().parents[1]
START = datetime(2027, 11, 2, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def obra() -> ObraContexto:
    return ObraContexto(load_obra(REPO / "config" / "obra_demo.yaml"))


def _obs(unit_id: str, step_code: str = "CERAMICA_ADHERENCIA", specialty: str = "REVESTIMIENTOS") -> ObservationRecord:
    return ObservationRecord(
        observation_id="obs_obra_1",
        unit_id=unit_id,
        room_code="BANO_PRINCIPAL",
        step_code=step_code,
        specialty=specialty,
        severity="CRITICAL",
        status="OPEN",
        summary="Palmeta hueca",
        recommended_action="Reponer",
        created_at="2027-11-02T12:00:00+00:00",
        sla_hours=48,
        contract_code="CT-2026-014",
        clause_ref="Cláusula 4.2",
    )


def test_obra_importada_es_ficticia_y_coherente(obra: ObraContexto) -> None:
    cfg = obra.config
    assert cfg.ficticio is True
    assert cfg.nombre == "Condominio Parque Los Boldos"
    assert len(cfg.unidades) == 12
    assert cfg.partidas["4.4"].pu_uf == pytest.approx(1.365)
    assert {a.edt for a in cfg.actividades} >= {"4.1.5", "4.2.5", "4.3.5"}


def test_piso_de_unidad() -> None:
    assert piso_de_unidad("DEPTO-302") == 3
    assert piso_de_unidad("DEPTO-101") == 1
    assert piso_de_unidad("BODEGA") is None


def test_piso_3_va_en_ruta_critica(obra: ObraContexto) -> None:
    ctx = obra.contexto("DEPTO-302", "CERAMICA_ADHERENCIA", "REVESTIMIENTOS")
    assert ctx is not None
    assert ctx.actividad.edt == "4.3.5"
    assert ctx.actividad.ruta_critica and ctx.actividad.holgura_dh == 0
    assert ctx.hito_siguiente is not None and ctx.hito_siguiente.edt == "9.1"
    assert ctx.partida is not None and ctx.partida.pu_clp == 55965
    imp = ObraContexto.impacto_opcion(ctx, "X", "Reparar", "2027-11-02T09:00", "2027-11-03T12:00", 1)
    assert imp.dias_obra == 2 and imp.atraso_potencial_dh == 2 and not imp.cabe_en_holgura
    assert imp.valor_contrato_superficie_clp == 55965


def test_piso_1_tiene_holgura(obra: ObraContexto) -> None:
    ctx = obra.contexto("DEPTO-101", "CERAMICA_ADHERENCIA", "REVESTIMIENTOS")
    assert ctx is not None and ctx.actividad.holgura_dh == 63
    imp = ObraContexto.impacto_opcion(ctx, "X", "Reparar", "2027-09-30T09:00", "2027-10-01T12:00", None)
    assert imp.cabe_en_holgura and imp.atraso_potencial_dh == 0


def test_unidad_o_paso_fuera_de_la_obra(obra: ObraContexto) -> None:
    assert obra.contexto("DEPTO-402", "CERAMICA_ADHERENCIA", "REVESTIMIENTOS") is None
    # Sin cruce por paso, usa la especialidad.
    ctx = obra.contexto("DEPTO-201", "OTRO_PASO", "ELECTRICIDAD")
    assert ctx is not None and ctx.actividad.edt == "4.2.4" and ctx.partida.codigo == "6.1"


def test_planner_agrega_contexto_sin_cambiar_recomendacion(obra: ObraContexto) -> None:
    playbooks = load_playbooks(REPO / "config" / "remediation_playbooks.yaml")
    sin_obra = RemediationPlanner(playbooks, demo_dias_habiles=True)
    con_obra = RemediationPlanner(playbooks, demo_dias_habiles=True, obra=obra)
    a = sin_obra.propose_options(_obs("DEPTO-302"), None, START)
    b = con_obra.propose_options(_obs("DEPTO-302"), None, START)
    assert a.contexto_obra is None
    assert b.contexto_obra is not None
    assert len(b.contexto_obra.impactos) == len(b.opciones)
    assert a.recomendacion_id == b.recomendacion_id
    assert [o.resumen for o in a.opciones] == [o.resumen for o in b.opciones]
    assert "ruta crítica" in b.motivo_recomendacion
    plan = con_obra.build_plan(_obs("DEPTO-302"), None, b.recomendacion_id, START)
    assert plan.contexto_obra is not None and len(plan.contexto_obra.impactos) == 1


@pytest.mark.parametrize("unit", ["DEPTO-1302", "DEPTO-399", "OTRA-302", "DEPTO-405", "302"])
def test_rechaza_unidades_ajenas(obra, unit):
    assert obra.contexto(unit, "CERAMICA_ADHERENCIA", "REVESTIMIENTOS") is None


def test_ocupacion_laboral_y_limites(obra):
    ctx = obra.contexto("DEPTO-302", "CERAMICA_ADHERENCIA", "REVESTIMIENTOS")
    def impacto(a, b):
        return obra.impacto_opcion(ctx, "X", "Reparar", a, b, None)

    assert impacto("2027-10-22T09:00", "2027-10-25T08:30").atraso_potencial_dh == 2
    assert impacto("2027-10-22T09:00", "2027-10-25T00:00").dias_obra == 1
    assert impacto("2027-10-23T09:00", "2027-10-24T12:00").dias_obra == 0
    for a, b in [("2026-12-21", "2026-12-22"), ("2027-12-14", "2027-12-16")]:
        imp = impacto(a, b)
        assert imp.cabe_en_holgura is None and imp.atraso_potencial_dh is None
        assert "Recepción" not in imp.texto
