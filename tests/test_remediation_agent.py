"""Pruebas del agente de soluciones y planificación (humano en el ciclo)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from aguila.backend.app import AppSettings, create_app
from aguila.backend.remediation_agent import RemediationAgentService, _PlanText, _ProposalText
from aguila.domain.loaders import find_step, load_inspection_protocols
from aguila.domain.models import ObservationRecord
from aguila.domain.remediation import (
    RemediationPlanner,
    WorkCalendar,
    WorkWindow,
    load_playbooks,
    resolve_timezone,
)

CHILE = timezone(timedelta(hours=-3))
# Martes 15-12-2026 09:00 hora de Chile (día hábil).
TUESDAY_9AM = datetime(2026, 12, 15, 9, 0, tzinfo=CHILE)
# Sábado 19-12-2026 14:00, después de la jornada del sábado.
SATURDAY_2PM = datetime(2026, 12, 19, 14, 0, tzinfo=CHILE)


def _planner() -> RemediationPlanner:
    return RemediationPlanner(load_playbooks(Path("config/remediation_playbooks.yaml")))


def _obs(step_code: str = "CERAMICA_ADHERENCIA", created: datetime = TUESDAY_9AM, **kw) -> ObservationRecord:
    data = dict(
        observation_id="obs_test",
        unit_id="DEPTO-402",
        room_code="BANO_PRINCIPAL",
        step_code=step_code,
        specialty="REVESTIMIENTOS",
        subcontractor_id="SUB-CERAMICAS-SUR",
        contract_code="CT-2026-014",
        clause_ref="Cláusula 4.2",
        sla_hours=48,
        severity="CRITICAL",
        status="OPEN",
        summary="Palmeta hueca",
        recommended_action="Reponer palmeta",
        created_at=created.isoformat(),
    )
    data.update(kw)
    return ObservationRecord(**data)


def test_playbooks_yaml_is_valid_and_covers_demo_findings() -> None:
    cfg = load_playbooks(Path("config/remediation_playbooks.yaml"))
    assert {"CERAMICA_ADHERENCIA", "SELLO_SILICONA_TINA", "BANO_ACCESIBLE"} <= set(cfg.playbooks)
    for pb in cfg.playbooks.values():
        assert 2 <= len(pb.opciones) <= 3
        assert sum(o.preferida for o in pb.opciones) == 1


def test_palmeta_hueca_proposes_three_options_and_recommends_one_within_sla() -> None:
    proposal = _planner().propose_options(_obs(), None, TUESDAY_9AM)
    ids = [o.option_id for o in proposal.opciones]
    assert ids == ["REPOSICION_PUNTUAL", "INYECCION_RESINA", "RECAMBIO_PANO"]
    assert proposal.fuente == "PLAYBOOK"
    assert proposal.requiere_eleccion_humana is True
    assert proposal.recomendacion_id == "REPOSICION_PUNTUAL"
    assert sum(o.recomendada for o in proposal.opciones) == 1
    by_id = {o.option_id: o for o in proposal.opciones}
    assert by_id["REPOSICION_PUNTUAL"].resumen.cumple_plazo_contractual is True
    assert by_id["RECAMBIO_PANO"].resumen.cumple_plazo_contractual is False
    assert by_id["INYECCION_RESINA"].resumen.costo_total_clp < by_id["REPOSICION_PUNTUAL"].resumen.costo_total_clp
    assert "Estimados de referencia" in proposal.aviso


def test_when_nothing_fits_sla_recommends_preferred_and_asks_extension() -> None:
    proposal = _planner().propose_options(_obs(created=SATURDAY_2PM), None, SATURDAY_2PM)
    assert proposal.recomendacion_id == "REPOSICION_PUNTUAL"
    assert "ampliación" in proposal.motivo_recomendacion


def test_demo_mode_treats_weekend_as_working_day() -> None:
    cfg = load_playbooks(Path("config/remediation_playbooks.yaml"))
    demo = RemediationPlanner(cfg, demo_dias_habiles=True)
    proposal = demo.propose_options(_obs(created=SATURDAY_2PM), None, SATURDAY_2PM)
    by_id = {o.option_id: o for o in proposal.opciones}
    assert proposal.recomendacion_id == "REPOSICION_PUNTUAL"
    assert by_id["REPOSICION_PUNTUAL"].resumen.cumple_plazo_contractual is True
    plan = demo.build_plan(_obs(created=SATURDAY_2PM), None, "REPOSICION_PUNTUAL", SATURDAY_2PM)
    assert plan.programacion.calendario == "DEMO_TODOS_HABILES"
    # El trabajo arranca el mismo sábado, sin esperar al lunes.
    assert plan.programacion.inicio.startswith("2026-12-19T14:00")
    # La jornada real del YAML no cambia.
    assert _planner().build_plan(_obs(), None, "REPOSICION_PUNTUAL", SATURDAY_2PM).programacion.calendario == "JORNADA_OBRA"


def test_plan_has_resources_budget_and_schedule() -> None:
    plan = _planner().build_plan(_obs(), None, "REPOSICION_PUNTUAL", TUESDAY_9AM)
    assert plan.recursos.humanos and plan.recursos.tecnicos and plan.recursos.infraestructura
    b = plan.presupuesto
    assert b.costo_directo_clp == sum(l.subtotal_clp for l in b.partidas)
    assert b.total_clp == b.costo_directo_clp + b.gastos_generales_clp + b.contingencia_clp
    assert "CT-2026-014" in b.cargo_sugerido

    sched = plan.programacion
    assert sched.inicio.startswith("2026-12-15T09:00")
    tasks = {t.tarea_id: t for t in sched.tareas}
    # Las dependencias se respetan.
    assert tasks["T2"].inicio >= tasks["T1"].termino
    # Curados (espera) corren fuera de jornada; el trabajo espera la jornada siguiente.
    assert tasks["T6"].tipo == "ESPERA"
    assert tasks["T5"].inicio.startswith("2026-12-16T08:00")
    assert tasks["T7"].inicio.startswith("2026-12-17T08:00")
    assert sched.cumple_plazo_contractual is True and sched.holgura_horas > 0
    assert sched.alerta is None


def test_unknown_option_raises() -> None:
    with pytest.raises(KeyError):
        _planner().build_plan(_obs(), None, "NO_EXISTE", TUESDAY_9AM)


def test_generic_fallback_for_steps_without_playbook() -> None:
    proto = load_inspection_protocols(Path("config/inspection_protocols.yaml")).value
    step = find_step(proto, "TABLERO_ELECTRICO", "DIFERENCIAL_Y_ROTULACION")
    obs = _obs(step_code="DIFERENCIAL_Y_ROTULACION", specialty="ELECTRICIDAD", room_code="TABLERO_ELECTRICO")
    proposal = _planner().propose_options(obs, step, TUESDAY_9AM)
    assert proposal.fuente == "PLANTILLA_GENERICA"
    assert len(proposal.opciones) == 2
    assert proposal.opciones[0].descripcion == step.remediation_template
    plan = _planner().build_plan(obs, step, "REPARACION_SEGUN_PROTOCOLO", TUESDAY_9AM)
    assert plan.recursos.humanos[0].descripcion.startswith("Instalador eléctrico SEC")


def test_work_calendar_spans_days_and_skips_sunday() -> None:
    cal = WorkCalendar(
        [WorkWindow(dia=d, inicio=8, fin=17) for d in range(5)] + [WorkWindow(dia=5, inicio=8, fin=13)],
        resolve_timezone("America/Santiago"),
    )
    friday_4pm = datetime(2026, 12, 18, 16, 0, tzinfo=CHILE)
    end = cal.add_work(friday_4pm, 3)  # 1 h viernes + 2 h sábado
    assert end.astimezone(CHILE).isoformat().startswith("2026-12-19T10:00")
    sunday = datetime(2026, 12, 20, 10, 0, tzinfo=CHILE)
    assert cal.next_working(sunday).astimezone(CHILE).isoformat().startswith("2026-12-21T08:00")


def test_llm_text_is_used_but_never_changes_numbers() -> None:
    service = RemediationAgentService(_planner(), inference_url="http://modelo.local")
    baseline = _planner().propose_options(_obs(), None, TUESDAY_9AM)

    async def fake_chat(context, schema):
        if schema is _ProposalText:
            return _ProposalText(
                opciones=[
                    {"option_id": "REPOSICION_PUNTUAL", "justificacion": "Corrige la causa con pocas piezas."},
                    {"option_id": "INYECCION_RESINA", "justificacion": "Cuesta $1.000.000 menos."},
                ]
            )
        return _PlanText(resumen="Plan breve y ordenado para el encargado.")

    service._chat = fake_chat  # type: ignore[method-assign]
    proposal = asyncio.run(service.propose(_obs(), None, TUESDAY_9AM))
    assert proposal.engine == "REMOTE_LLM"
    by_id = {o.option_id: o for o in proposal.opciones}
    assert by_id["REPOSICION_PUNTUAL"].justificacion == "Corrige la causa con pocas piezas."
    # Texto con montos se descarta y queda el determinista.
    assert "$" not in by_id["INYECCION_RESINA"].justificacion
    assert proposal.recomendacion_id == baseline.recomendacion_id
    assert [o.resumen for o in proposal.opciones] == [o.resumen for o in baseline.opciones]

    plan, engine = asyncio.run(service.plan(_obs(), None, "REPOSICION_PUNTUAL", TUESDAY_9AM))
    assert engine == "REMOTE_LLM" and plan.resumen == "Plan breve y ordenado para el encargado."


def test_without_model_everything_is_deterministic() -> None:
    service = RemediationAgentService(_planner(), inference_url="")
    proposal = asyncio.run(service.propose(_obs(), None, TUESDAY_9AM))
    assert proposal.engine == "DETERMINISTIC_FALLBACK"
    plan, engine = asyncio.run(service.plan(_obs(), None, "INYECCION_RESINA", TUESDAY_9AM))
    assert engine == "DETERMINISTIC_FALLBACK" and plan.resumen


def test_api_human_in_the_loop_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AGUILA_INFERENCE_URL", raising=False)
    app = create_app(
        AppSettings(
            db_path=tmp_path / "rem.db",
            evidence_dir=tmp_path / "ev",
            development=True,
            offline_mode=True,
            seed_on_startup=False,
        )
    )
    client = TestClient(app)
    created = client.post(
        "/api/v1/observations",
        data={
            "observation_id": "obs_rem_1",
            "unit_id": "DEPTO-402",
            "room_code": "BANO_PRINCIPAL",
            "step_code": "CERAMICA_ADHERENCIA",
            "inspector_note": "Palmeta suena hueca.",
        },
    )
    assert created.status_code == 201

    start = TUESDAY_9AM.isoformat()
    opts = client.get("/api/v1/observations/obs_rem_1/remediation/options", params={"start_at": start})
    assert opts.status_code == 200
    body = opts.json()
    assert len(body["proposal"]["opciones"]) == 3
    assert body["decision"] is None

    assert client.get("/api/v1/observations/obs_rem_1/remediation/plan").status_code == 404
    assert client.get("/api/v1/observations/nope/remediation/options").status_code == 404

    choice = {
        "option_id": "REPOSICION_PUNTUAL",
        "actor_id": "Rodrigo Morales",
        "actor_role": "SITE_MANAGER",
        "rationale": "Hay piezas del mismo lote en bodega.",
        "start_at": start,
    }
    # Un inspector no puede elegir la solución.
    denied = client.post(
        "/api/v1/observations/obs_rem_1/remediation/plan",
        headers={"X-Actor-Role": "INSPECTOR"},
        json={**choice, "actor_role": "INSPECTOR"},
    )
    assert denied.status_code == 403
    bad = client.post(
        "/api/v1/observations/obs_rem_1/remediation/plan",
        headers={"X-Actor-Role": "SITE_MANAGER"},
        json={**choice, "option_id": "INVENTADA"},
    )
    assert bad.status_code == 422

    ok = client.post(
        "/api/v1/observations/obs_rem_1/remediation/plan",
        headers={"X-Actor-Role": "SITE_MANAGER"},
        json=choice,
    )
    assert ok.status_code == 200
    decision = ok.json()["decision"]
    assert decision["chosen_by"] == "Rodrigo Morales"
    assert decision["plan"]["presupuesto"]["total_clp"] > 0
    assert decision["plan"]["programacion"]["tareas"]
    # Elegir un plan no cierra ni cambia el estado del hallazgo.
    assert ok.json()["observation"]["status"] == "OPEN"

    stored = client.get("/api/v1/observations/obs_rem_1/remediation/plan")
    assert stored.status_code == 200
    assert stored.json()["decision"]["option_id"] == "REPOSICION_PUNTUAL"
