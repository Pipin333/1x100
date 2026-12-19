"""Agente de soluciones y planificación: opciones de reparación y plan determinista.

Flujo (humano en el ciclo):

1. Un hallazgo "no cumple" queda registrado como observación.
2. ``propose_options`` arma 2 o 3 soluciones desde un playbook (o desde el
   ``remediation_template`` del paso si no hay playbook) y recomienda una.
3. Una persona autorizada elige una opción.
4. ``build_plan`` desarrolla la opción elegida en tres partes: recursos
   (técnicos, infraestructura, humanos), presupuesto y programación de plazos,
   y la compara con el plazo contractual de corrección (SLA).

Todos los números salen de ``config/remediation_playbooks.yaml``: son estimados de
referencia con datos de ejemplo. Un modelo de lenguaje, si está disponible, solo
redacta textos; nunca cambia cifras ni elige por la persona.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, ValidationError, model_validator

from aguila.domain.models import InspectionStepDefinition, ObservationRecord
from aguila.domain.obra_contexto import ContextoObra, ObraContexto

AVISO_ESTIMADOS = (
    "Estimados de referencia con datos de ejemplo: no son cotización ni programación "
    "contractual. Un profesional debe validarlos antes de ejecutar."
)

ResourceKind = Literal["HUMANO", "TECNICO", "INFRAESTRUCTURA"]


# --- Configuración (playbooks) ---


class HumanResourceDef(BaseModel):
    rol: str = Field(min_length=1)
    cantidad: int = Field(default=1, ge=1)
    horas: float = Field(gt=0)
    tarifa_hh: int = Field(ge=0)


class MaterialResourceDef(BaseModel):
    item: str = Field(min_length=1)
    unidad: str = Field(default="global", min_length=1)
    cantidad: float = Field(default=1, gt=0)
    precio_unitario: int = Field(ge=0)


class ResourcesDef(BaseModel):
    humanos: list[HumanResourceDef] = Field(default_factory=list)
    tecnicos: list[MaterialResourceDef] = Field(default_factory=list)
    infraestructura: list[MaterialResourceDef] = Field(default_factory=list)


class TaskDef(BaseModel):
    tarea_id: str = Field(min_length=1)
    nombre: str = Field(min_length=1)
    horas: float = Field(gt=0)
    recurso: str = ""
    espera: bool = False
    depende_de: list[str] = Field(default_factory=list)


class OptionDef(BaseModel):
    option_id: str = Field(min_length=1)
    titulo: str = Field(min_length=1)
    descripcion: str = Field(min_length=1)
    cuando_conviene: str = ""
    riesgos: list[str] = Field(default_factory=list)
    preferida: bool = False
    recursos: ResourcesDef
    tareas: list[TaskDef] = Field(min_length=1)

    @model_validator(mode="after")
    def _check_dependencies(self) -> "OptionDef":
        seen: set[str] = set()
        for task in self.tareas:
            missing = [d for d in task.depende_de if d not in seen]
            if missing:
                raise ValueError(
                    f"{self.option_id}/{task.tarea_id}: depende de tareas no definidas antes: {missing}"
                )
            seen.add(task.tarea_id)
        return self


class PlaybookDef(BaseModel):
    hallazgo_tipo: str = Field(min_length=1)
    opciones: list[OptionDef] = Field(min_length=2, max_length=3)


class WorkWindow(BaseModel):
    dia: int = Field(ge=0, le=6)
    inicio: int = Field(ge=0, le=23)
    fin: int = Field(ge=1, le=24)


class GenericRate(BaseModel):
    rol: str
    tarifa_hh: int = Field(ge=0)


class PlaybooksConfig(BaseModel):
    playbooks_version: str
    moneda: str = "CLP"
    gastos_generales_pct: float = Field(default=0.0, ge=0, le=100)
    contingencia_pct: float = Field(default=0.0, ge=0, le=100)
    zona_horaria: str = "America/Santiago"
    jornada: list[WorkWindow] = Field(min_length=1)
    tarifas_genericas: dict[str, GenericRate] = Field(default_factory=dict)
    playbooks: dict[str, PlaybookDef] = Field(default_factory=dict)


def load_playbooks(path: Path) -> PlaybooksConfig:
    """Carga y valida el YAML de playbooks. Lanza ``ValueError`` si es inválido."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return PlaybooksConfig.model_validate(raw)
    except (OSError, yaml.YAMLError, ValidationError) as exc:
        raise ValueError(f"Playbooks de solución inválidos: {exc}") from exc


# --- Salidas ---


class OptionSummary(BaseModel):
    """Resumen comparable de una opción, antes de que la persona elija."""

    costo_total_clp: int
    duracion_horas_trabajo: float
    termino_estimado: str
    cumple_plazo_contractual: bool | None
    holgura_horas: float | None


class RemediationOption(BaseModel):
    option_id: str
    titulo: str
    descripcion: str
    cuando_conviene: str
    riesgos: list[str]
    recomendada: bool = False
    justificacion: str = ""
    resumen: OptionSummary


class RemediationProposal(BaseModel):
    observation_id: str
    hallazgo_tipo: str
    fuente: Literal["PLAYBOOK", "PLANTILLA_GENERICA"]
    opciones: list[RemediationOption]
    recomendacion_id: str
    motivo_recomendacion: str
    plazo_contractual_vence: str | None
    requiere_eleccion_humana: Literal[True] = True
    aviso: str = AVISO_ESTIMADOS
    engine: Literal["REMOTE_LLM", "DETERMINISTIC_FALLBACK"] = "DETERMINISTIC_FALLBACK"
    # Gantt y presupuesto de la obra (si está cargada y la unidad le pertenece).
    contexto_obra: ContextoObra | None = None


class ResourceLine(BaseModel):
    tipo: ResourceKind
    descripcion: str
    unidad: str
    cantidad: float
    precio_unitario_clp: int
    subtotal_clp: int


class BudgetSummary(BaseModel):
    moneda: str
    partidas: list[ResourceLine]
    costo_directo_clp: int
    gastos_generales_pct: float
    gastos_generales_clp: int
    contingencia_pct: float
    contingencia_clp: int
    total_clp: int
    cargo_sugerido: str


class ScheduledTask(BaseModel):
    tarea_id: str
    nombre: str
    recurso: str
    tipo: Literal["TRABAJO", "ESPERA"]
    horas: float
    inicio: str
    termino: str
    depende_de: list[str]


class ScheduleSummary(BaseModel):
    zona_horaria: str
    calendario: Literal["JORNADA_OBRA", "DEMO_TODOS_HABILES"] = "JORNADA_OBRA"
    inicio: str
    termino: str
    horas_trabajo: float
    tareas: list[ScheduledTask]
    plazo_contractual_vence: str | None
    cumple_plazo_contractual: bool | None
    holgura_horas: float | None
    alerta: str | None = None


class ResourcePlan(BaseModel):
    humanos: list[ResourceLine]
    tecnicos: list[ResourceLine]
    infraestructura: list[ResourceLine]


class RemediationPlan(BaseModel):
    observation_id: str
    option_id: str
    titulo: str
    resumen: str = ""
    recursos: ResourcePlan
    presupuesto: BudgetSummary
    programacion: ScheduleSummary
    contexto_obra: ContextoObra | None = None
    aviso: str = AVISO_ESTIMADOS


class RemediationDecision(BaseModel):
    """Elección humana de una opción y el plan resultante (se guarda en la observación)."""

    option_id: str
    chosen_by: str
    chosen_role: str
    chosen_at: str
    rationale: str = ""
    engine: Literal["REMOTE_LLM", "DETERMINISTIC_FALLBACK"] = "DETERMINISTIC_FALLBACK"
    plan: RemediationPlan


# --- Calendario de obra ---


def resolve_timezone(name: str) -> tzinfo:
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo(name)
    except Exception:  # noqa: BLE001 — sin base tz, usar hora de Chile continental
        return timezone(timedelta(hours=-3))


class WorkCalendar:
    """Avanza tiempo en horas de jornada (trabajo) o en horas corridas (espera)."""

    def __init__(self, windows: list[WorkWindow], tz: tzinfo) -> None:
        self.tz = tz
        self.windows: dict[int, list[tuple[int, int]]] = {}
        for w in windows:
            if w.fin > w.inicio:
                self.windows.setdefault(w.dia, []).append((w.inicio, w.fin))
        for spans in self.windows.values():
            spans.sort()
        if not self.windows:
            raise ValueError("La jornada no tiene ventanas de trabajo válidas.")

    def _day_spans(self, day: datetime) -> list[tuple[datetime, datetime]]:
        base = day.replace(hour=0, minute=0, second=0, microsecond=0)
        return [
            (base + timedelta(hours=a), base + timedelta(hours=b))
            for a, b in self.windows.get(day.weekday(), [])
        ]

    def next_working(self, moment: datetime) -> datetime:
        local = moment.astimezone(self.tz)
        for offset in range(0, 15):
            day = local + timedelta(days=offset) if offset else local
            if offset:
                day = day.replace(hour=0, minute=0, second=0, microsecond=0)
            for start, end in self._day_spans(day):
                if day < end:
                    return max(day, start)
        raise ValueError("No se encontró jornada de trabajo en 2 semanas.")

    def add_work(self, moment: datetime, hours: float) -> datetime:
        remaining = timedelta(hours=hours)
        current = self.next_working(moment)
        for _ in range(0, 400):
            span_end = next(
                end for start, end in self._day_spans(current) if start <= current < end
            )
            available = span_end - current
            if remaining <= available:
                return current + remaining
            remaining -= available
            current = self.next_working(span_end)
        raise ValueError("Duración de trabajo fuera de rango.")


# --- Planificador ---


def _round_money(value: float) -> int:
    return int(round(value))


def _iso(moment: datetime) -> str:
    return moment.isoformat(timespec="minutes")


class RemediationPlanner:
    """Arma opciones y planes deterministas desde los playbooks."""

    def __init__(
        self,
        config: PlaybooksConfig,
        *,
        demo_dias_habiles: bool = False,
        obra: ObraContexto | None = None,
    ) -> None:
        """``demo_dias_habiles``: solo para la demo, todos los días cuentan como hábiles
        (horario del lunes), así un hallazgo de fin de semana se programa igual que uno
        de día hábil. En obra real queda en False y rige la jornada del YAML."""
        self.config = config
        self.obra = obra
        self.tz = resolve_timezone(config.zona_horaria)
        self.demo_dias_habiles = demo_dias_habiles
        windows = config.jornada
        if demo_dias_habiles:
            weekday = [w for w in config.jornada if w.dia == 0] or config.jornada[:1]
            windows = [
                WorkWindow(dia=d, inicio=w.inicio, fin=w.fin) for d in range(7) for w in weekday
            ]
        self.calendar = WorkCalendar(windows, self.tz)

    # Opciones -----------------------------------------------------------

    def option_defs(
        self, observation: ObservationRecord, step: InspectionStepDefinition | None
    ) -> tuple[str, Literal["PLAYBOOK", "PLANTILLA_GENERICA"], list[OptionDef]]:
        playbook = self.config.playbooks.get(observation.step_code)
        if playbook is not None:
            return playbook.hallazgo_tipo, "PLAYBOOK", playbook.opciones
        return (
            step.title if step is not None else observation.summary or observation.step_code,
            "PLANTILLA_GENERICA",
            self._generic_options(observation, step),
        )

    def _generic_options(
        self, observation: ObservationRecord, step: InspectionStepDefinition | None
    ) -> list[OptionDef]:
        rate = self.config.tarifas_genericas.get(observation.specialty) or GenericRate(
            rol="Maestro de especialidad", tarifa_hh=9000
        )
        template = (
            step.remediation_template
            if step is not None
            else observation.recommended_action or "Corregir según protocolo de inspección."
        )
        return [
            OptionDef(
                option_id="REPARACION_SEGUN_PROTOCOLO",
                titulo="Reparación según el protocolo de inspección",
                descripcion=template,
                cuando_conviene="Cuando la causa es clara y la reparación del protocolo aplica directo.",
                riesgos=[
                    "Plantilla genérica: cantidades y duraciones deben completarse con el subcontratista."
                ],
                preferida=True,
                recursos=ResourcesDef(
                    humanos=[
                        HumanResourceDef(rol=rate.rol, horas=4, tarifa_hh=rate.tarifa_hh),
                        HumanResourceDef(rol="Ayudante", horas=4, tarifa_hh=5500),
                    ],
                    tecnicos=[
                        MaterialResourceDef(
                            item="Materiales de reparación (por definir)", precio_unitario=25000
                        )
                    ],
                    infraestructura=[
                        MaterialResourceDef(
                            item="Protección del recinto y retiro de residuos", precio_unitario=6000
                        )
                    ],
                ),
                tareas=[
                    TaskDef(tarea_id="T1", nombre="Coordinar acceso y proteger recinto", horas=0.5, recurso="Ayudante"),
                    TaskDef(tarea_id="T2", nombre="Ejecutar reparación según protocolo", horas=3.5, recurso=rate.rol, depende_de=["T1"]),
                    TaskDef(tarea_id="T3", nombre="Verificación y foto después para el cierre", horas=0.5, recurso="Inspector de calidad", depende_de=["T2"]),
                ],
            ),
            OptionDef(
                option_id="EVALUACION_ESPECIALISTA",
                titulo="Visita de especialista antes de reparar",
                descripcion="Diagnosticar la causa con un especialista y definir la reparación antes de intervenir.",
                cuando_conviene="Cuando la causa no es clara o el defecto puede repetirse en otras unidades.",
                riesgos=["Suma tiempo: la reparación se programa después del diagnóstico."],
                recursos=ResourcesDef(
                    humanos=[HumanResourceDef(rol=f"Especialista ({rate.rol})", horas=2, tarifa_hh=rate.tarifa_hh * 2)],
                    infraestructura=[MaterialResourceDef(item="Acceso coordinado al recinto", precio_unitario=0)],
                ),
                tareas=[
                    TaskDef(tarea_id="T1", nombre="Visita y diagnóstico del especialista", horas=2, recurso=f"Especialista ({rate.rol})"),
                    TaskDef(tarea_id="T2", nombre="Informe de causa y reparación propuesta", horas=2, recurso=f"Especialista ({rate.rol})", depende_de=["T1"]),
                ],
            ),
        ]

    def summarize(
        self, observation: ObservationRecord, option: OptionDef, start: datetime
    ) -> OptionSummary:
        budget = self._budget(option, observation)
        schedule = self._schedule(option, observation, start)
        return OptionSummary(
            costo_total_clp=budget.total_clp,
            duracion_horas_trabajo=schedule.horas_trabajo,
            termino_estimado=schedule.termino,
            cumple_plazo_contractual=schedule.cumple_plazo_contractual,
            holgura_horas=schedule.holgura_horas,
        )

    def propose_options(
        self,
        observation: ObservationRecord,
        step: InspectionStepDefinition | None,
        start: datetime,
    ) -> RemediationProposal:
        hallazgo_tipo, fuente, defs = self.option_defs(observation, step)
        options = [
            RemediationOption(
                option_id=o.option_id,
                titulo=o.titulo,
                descripcion=o.descripcion,
                cuando_conviene=o.cuando_conviene,
                riesgos=list(o.riesgos),
                resumen=self.summarize(observation, o, start),
            )
            for o in defs
        ]
        rec_id, motivo = self._recommend(defs, options)
        contexto = self._contexto_obra(observation, defs, start)
        motivo = self._motivo_con_obra(motivo, rec_id, options, contexto)
        for opt in options:
            opt.recomendada = opt.option_id == rec_id
            opt.justificacion = self._default_justification(opt, rec_id, motivo)
        deadline = self._deadline(observation)
        return RemediationProposal(
            observation_id=observation.observation_id,
            hallazgo_tipo=hallazgo_tipo,
            fuente=fuente,
            opciones=options,
            recomendacion_id=rec_id,
            motivo_recomendacion=motivo,
            plazo_contractual_vence=_iso(deadline) if deadline else None,
            contexto_obra=contexto,
        )

    @staticmethod
    def _motivo_con_obra(
        motivo: str,
        rec_id: str,
        options: list[RemediationOption],
        contexto: ContextoObra | None,
    ) -> str:
        """Agrega el aviso de ruta crítica al motivo. No cambia la opción recomendada:
        la persona decide si prioriza plazo de obra o solución técnica."""
        if contexto is None:
            return motivo
        impactos = {i.option_id: i for i in contexto.impactos}
        rec = impactos.get(rec_id)
        if rec is None or not rec.atraso_potencial_dh or not contexto.actividad.ruta_critica:
            return motivo
        en_plazo = [
            o for o in options
            if o.option_id != rec_id and o.resumen.cumple_plazo_contractual is not False
            and impactos[o.option_id].atraso_potencial_dh is not None
        ]
        mas_rapida = min(
            en_plazo, key=lambda o: impactos[o.option_id].dias_obra, default=None
        )
        texto = (
            f"{motivo} Ojo: la actividad {contexto.actividad.edt} va en ruta crítica y esta "
            f"opción ocupa {rec.dias_obra} día(s) hábil(es) el recinto."
        )
        if mas_rapida and impactos[mas_rapida.option_id].dias_obra < rec.dias_obra:
            texto += (
                f" «{mas_rapida.titulo}» ocupa {impactos[mas_rapida.option_id].dias_obra} "
                "día(s) hábil(es), si la condición de la palmeta lo permite."
            )
        return texto

    # Contexto de obra (Gantt y presupuesto) -----------------------------

    def _contexto_obra(
        self, observation: ObservationRecord, defs: list[OptionDef], start: datetime
    ) -> ContextoObra | None:
        """Cruza el hallazgo con la obra: actividad, holgura, partida e impacto por opción."""
        if self.obra is None:
            return None
        ctx = self.obra.contexto(observation.unit_id, observation.step_code, observation.specialty)
        if ctx is None:
            return None
        for option in defs:
            sched = self._schedule(option, observation, start)
            m2 = sum(m.cantidad for m in option.recursos.tecnicos if m.unidad == "m2") or None
            ctx.impactos.append(
                ObraContexto.impacto_opcion(
                    ctx, option.option_id, option.titulo, sched.inicio, sched.termino, m2
                )
            )
        return ctx

    @staticmethod
    def _recommend(
        defs: list[OptionDef], options: list[RemediationOption]
    ) -> tuple[str, str]:
        preferred = next((d.option_id for d in defs if d.preferida), defs[0].option_id)
        by_id = {o.option_id: o for o in options}
        pref = by_id[preferred]
        if pref.resumen.cumple_plazo_contractual is not False:
            return preferred, "Es la solución técnica preferida para este tipo de hallazgo y entra en el plazo contractual."
        within = [o for o in options if o.resumen.cumple_plazo_contractual]
        if within:
            alt = min(within, key=lambda o: o.resumen.costo_total_clp)
            return (
                alt.option_id,
                f"La solución preferida ({pref.titulo}) no alcanza el plazo contractual; esta sí entra en plazo.",
            )
        return (
            preferred,
            "Ninguna opción entra en el plazo contractual: se recomienda la preferida y pedir ampliación de plazo.",
        )

    @staticmethod
    def _default_justification(opt: RemediationOption, rec_id: str, motivo: str) -> str:
        if opt.option_id == rec_id:
            return motivo
        if opt.resumen.cumple_plazo_contractual is False:
            return "Excede el plazo contractual de corrección."
        return opt.cuando_conviene

    # Plan ---------------------------------------------------------------

    def build_plan(
        self,
        observation: ObservationRecord,
        step: InspectionStepDefinition | None,
        option_id: str,
        start: datetime,
    ) -> RemediationPlan:
        _, _, defs = self.option_defs(observation, step)
        option = next((o for o in defs if o.option_id == option_id), None)
        if option is None:
            raise KeyError(option_id)
        budget = self._budget(option, observation)
        lines = budget.partidas
        return RemediationPlan(
            contexto_obra=self._contexto_obra(observation, [option], start),
            observation_id=observation.observation_id,
            option_id=option.option_id,
            titulo=option.titulo,
            recursos=ResourcePlan(
                humanos=[l for l in lines if l.tipo == "HUMANO"],
                tecnicos=[l for l in lines if l.tipo == "TECNICO"],
                infraestructura=[l for l in lines if l.tipo == "INFRAESTRUCTURA"],
            ),
            presupuesto=budget,
            programacion=self._schedule(option, observation, start),
        )

    def _budget(self, option: OptionDef, observation: ObservationRecord) -> BudgetSummary:
        lines: list[ResourceLine] = []
        for h in option.recursos.humanos:
            qty = h.cantidad * h.horas
            lines.append(
                ResourceLine(
                    tipo="HUMANO",
                    descripcion=f"{h.rol} ×{h.cantidad}",
                    unidad="HH",
                    cantidad=qty,
                    precio_unitario_clp=h.tarifa_hh,
                    subtotal_clp=_round_money(qty * h.tarifa_hh),
                )
            )
        for kind, items in (("TECNICO", option.recursos.tecnicos), ("INFRAESTRUCTURA", option.recursos.infraestructura)):
            for m in items:
                lines.append(
                    ResourceLine(
                        tipo=kind,  # type: ignore[arg-type]
                        descripcion=m.item,
                        unidad=m.unidad,
                        cantidad=m.cantidad,
                        precio_unitario_clp=m.precio_unitario,
                        subtotal_clp=_round_money(m.cantidad * m.precio_unitario),
                    )
                )
        direct = sum(l.subtotal_clp for l in lines)
        gg = _round_money(direct * self.config.gastos_generales_pct / 100)
        cont = _round_money((direct + gg) * self.config.contingencia_pct / 100)
        if observation.contract_code:
            cargo = (
                f"Costo a cargo del subcontratista responsable ({observation.contract_code}, "
                f"{observation.clause_ref}), sujeto a revisión contractual."
            )
        else:
            cargo = "Sin contrato asociado: definir quién asume el costo."
        return BudgetSummary(
            moneda=self.config.moneda,
            partidas=lines,
            costo_directo_clp=direct,
            gastos_generales_pct=self.config.gastos_generales_pct,
            gastos_generales_clp=gg,
            contingencia_pct=self.config.contingencia_pct,
            contingencia_clp=cont,
            total_clp=direct + gg + cont,
            cargo_sugerido=cargo,
        )

    def _deadline(self, observation: ObservationRecord) -> datetime | None:
        if not observation.sla_hours:
            return None
        try:
            created = datetime.fromisoformat(observation.created_at)
        except ValueError:
            return None
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        return (created + timedelta(hours=observation.sla_hours)).astimezone(self.tz)

    def _schedule(
        self, option: OptionDef, observation: ObservationRecord, start: datetime
    ) -> ScheduleSummary:
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        start = start.astimezone(self.tz)
        ends: dict[str, datetime] = {}
        tasks: list[ScheduledTask] = []
        work_hours = 0.0
        first_start: datetime | None = None
        for t in option.tareas:
            ready = max([start] + [ends[d] for d in t.depende_de])
            if t.espera:
                t_start = ready
                t_end = ready + timedelta(hours=t.horas)
            else:
                t_start = self.calendar.next_working(ready)
                t_end = self.calendar.add_work(t_start, t.horas)
                work_hours += t.horas
            first_start = t_start if first_start is None else min(first_start, t_start)
            ends[t.tarea_id] = t_end
            tasks.append(
                ScheduledTask(
                    tarea_id=t.tarea_id,
                    nombre=t.nombre,
                    recurso=t.recurso or ("—" if t.espera else ""),
                    tipo="ESPERA" if t.espera else "TRABAJO",
                    horas=t.horas,
                    inicio=_iso(t_start),
                    termino=_iso(t_end),
                    depende_de=list(t.depende_de),
                )
            )
        finish = max(ends.values())
        deadline = self._deadline(observation)
        cumple: bool | None = None
        holgura: float | None = None
        alerta: str | None = None
        if deadline is not None:
            holgura = math.floor((deadline - finish).total_seconds() / 360) / 10
            cumple = finish <= deadline
            if not cumple:
                alerta = (
                    f"El término estimado supera el plazo contractual por {abs(holgura):.1f} h: "
                    "solicitar ampliación o elegir otra opción."
                )
        return ScheduleSummary(
            zona_horaria=self.config.zona_horaria,
            calendario="DEMO_TODOS_HABILES" if self.demo_dias_habiles else "JORNADA_OBRA",
            inicio=_iso(first_start or start),
            termino=_iso(finish),
            horas_trabajo=round(work_hours, 2),
            tareas=tasks,
            plazo_contractual_vence=_iso(deadline) if deadline else None,
            cumple_plazo_contractual=cumple,
            holgura_horas=holgura,
            alerta=alerta,
        )
