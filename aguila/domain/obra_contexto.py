"""Contexto de la obra para el agente de soluciones: Gantt y presupuesto de la demo.

La obra de la demo es el proyecto B del paquete de la Hack 2026 CChC (Condominio
Parque Los Boldos, ficticio), importado a ``config/obra_demo.yaml`` con
``scripts/importar_obra_hackathon.py``. Para un hallazgo en una unidad, este módulo
responde:

- en qué piso está y qué actividad de terminaciones del Gantt la cubre, con su
  holgura, si va en ruta crítica y su avance real contra el plan a la fecha de corte;
- qué hito de recepción viene después;
- cuánto vale la partida del presupuesto afectada (precio unitario del contrato);
- para cada opción de reparación, cuántos días de obra ocupa y si cabe en la holgura.

El impacto en plazo es una estimación de referencia: supone que la reparación ocupa
el recinto (y la cuadrilla de esa actividad) los días que dura. No reprograma el Gantt.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, ValidationError

AVISO_OBRA = (
    "Obra ficticia de la Hack 2026 CChC: avance a la fecha de corte del Gantt y precios "
    "del presupuesto de ejemplo. Plazos estimados de lunes a viernes sin descontar feriados."
)

_UNIDAD_RE = re.compile(r"DEPTO-([0-9])([0-9]{2})")


# --- Configuración (config/obra_demo.yaml) ---


class PartidaDef(BaseModel):
    descripcion: str
    unidad: str
    cantidad: float = Field(ge=0)
    pu_uf: float = Field(ge=0)
    total_uf: float = Field(default=0, ge=0)


class ActividadDef(BaseModel):
    edt: str
    nombre: str
    inicio: str
    fin: str
    holgura_dh: int = Field(ge=0)
    critica: bool
    piso: int
    duracion_dh: int = Field(default=0, ge=0)
    avance_plan_pct: int = Field(ge=0, le=100)
    avance_real_pct: int = Field(ge=0, le=100)


class HitoDef(BaseModel):
    edt: str
    nombre: str
    inicio: str
    fin: str
    critica: bool = False


class CruceDef(BaseModel):
    actividad: int = Field(ge=1, description="Sufijo del EDT 4.<piso>.<actividad> del Gantt.")
    partida: str


class ObraConfig(BaseModel):
    obra_version: str
    ficticio: bool = True
    fuente: str
    obra_id: str
    nombre: str
    ubicacion: str = ""
    uf_clp: int = Field(gt=0)
    total_con_iva_uf: float = 0
    inicio_obra: str
    fecha_corte: str
    spi_corte: float | None = None
    pisos: list[int]
    unidades: list[str]
    cruce_pasos: dict[str, CruceDef] = Field(default_factory=dict)
    cruce_especialidades: dict[str, CruceDef] = Field(default_factory=dict)
    partidas: dict[str, PartidaDef]
    actividades: list[ActividadDef]
    hitos: list[HitoDef] = Field(default_factory=list)


def load_obra(path: Path) -> ObraConfig:
    """Carga y valida la obra de la demo. Lanza ``ValueError`` si es inválida."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return ObraConfig.model_validate(raw)
    except (OSError, yaml.YAMLError, ValidationError) as exc:
        raise ValueError(f"Obra de la demo inválida: {exc}") from exc


# --- Salidas ---


class ActividadGantt(BaseModel):
    edt: str
    nombre: str
    inicio: str
    fin: str
    holgura_dh: int
    ruta_critica: bool
    avance_plan_pct: int
    avance_real_pct: int


class PartidaPresupuesto(BaseModel):
    codigo: str
    descripcion: str
    unidad: str
    pu_uf: float
    pu_clp: int


class HitoSiguiente(BaseModel):
    edt: str
    nombre: str
    fecha: str


class ImpactoOpcion(BaseModel):
    option_id: str
    dias_obra: int = Field(description="Días laborables estimados de ocupación, de lunes a viernes.")
    cabe_en_holgura: bool | None
    atraso_potencial_dh: int | None
    superficie_m2: float | None = None
    valor_contrato_superficie_clp: int | None = Field(
        default=None,
        description="Lo que vale esa superficie a precio unitario del contrato (referencia).",
    )
    texto: str


class ContextoObra(BaseModel):
    obra: str
    obra_ficticia: bool
    fecha_corte: str
    spi_corte: float | None
    unidad: str
    piso: int
    actividad: ActividadGantt
    hito_siguiente: HitoSiguiente | None
    partida: PartidaPresupuesto | None
    impacto: str
    impactos: list[ImpactoOpcion] = Field(default_factory=list)
    aviso: str = AVISO_OBRA


# --- Lógica ---


def piso_de_unidad(unit_id: str) -> int | None:
    """``DEPTO-302`` → 3. Devuelve None si la unidad no sigue el patrón piso+número."""
    match = _UNIDAD_RE.fullmatch(unit_id.strip().upper())
    return int(match.group(1)) if match else None


def _fecha(value: str) -> str:
    return value[:10]


def _dias_habiles(inicio: str, termino: str) -> int:
    """Aproximación del Gantt de lunes a viernes, sin calendario de feriados.

    Cada jornada tocada por la ocupación cuenta una vez. El final es exclusivo.
    """
    a, b = datetime.fromisoformat(inicio), datetime.fromisoformat(termino)
    if b <= a:
        return 0
    ultimo = (b - timedelta(microseconds=1)).date()
    semanas, resto = divmod((ultimo - a.date()).days + 1, 7)
    return semanas * 5 + sum((a.weekday() + i) % 7 < 5 for i in range(resto))


def _fmt_clp(value: int) -> str:
    return "$" + f"{value:,}".replace(",", ".")


class ObraContexto:
    """Cruza un hallazgo con el Gantt y el presupuesto de la obra de la demo."""

    def __init__(self, config: ObraConfig) -> None:
        self.config = config
        self._actividades = {a.edt: a for a in config.actividades}

    def _cruce(self, step_code: str, specialty: str) -> CruceDef | None:
        return self.config.cruce_pasos.get(step_code) or self.config.cruce_especialidades.get(
            specialty
        )

    def _hito_siguiente(self, fin_actividad: str) -> HitoSiguiente | None:
        siguientes = sorted(
            (h for h in self.config.hitos if h.inicio > fin_actividad), key=lambda h: h.inicio
        )
        if not siguientes:
            return None
        h = siguientes[0]
        return HitoSiguiente(edt=h.edt, nombre=h.nombre, fecha=h.inicio)

    def contexto(self, unit_id: str, step_code: str, specialty: str) -> ContextoObra | None:
        """Contexto del hallazgo, o None si la unidad o el paso no están en la obra."""
        unit_id = unit_id.strip().upper()
        if unit_id not in self.config.unidades:
            return None
        piso = piso_de_unidad(unit_id)
        cruce = self._cruce(step_code, specialty)
        if piso is None or cruce is None or piso not in self.config.pisos:
            return None
        act = self._actividades.get(f"4.{piso}.{cruce.actividad}")
        if act is None:
            return None
        partida_def = self.config.partidas.get(cruce.partida)
        partida = (
            PartidaPresupuesto(
                codigo=cruce.partida,
                descripcion=partida_def.descripcion,
                unidad=partida_def.unidad,
                pu_uf=partida_def.pu_uf,
                pu_clp=int(round(partida_def.pu_uf * self.config.uf_clp)),
            )
            if partida_def
            else None
        )
        hito = self._hito_siguiente(act.fin)
        estado = (
            "ya terminó"
            if act.avance_real_pct >= 100
            else f"lleva {act.avance_real_pct}% real contra {act.avance_plan_pct}% planificado"
        )
        if act.critica and act.holgura_dh == 0:
            holgura = "va en ruta crítica, sin holgura"
        else:
            holgura = f"tiene {act.holgura_dh} días hábiles de holgura"
        impacto = (
            f"{unit_id} está en el piso {piso}. La actividad {act.edt} «{act.nombre}» {holgura} "
            f"y {estado} al corte del {_fecha(self.config.fecha_corte)}."
        )
        if hito and act.critica and act.holgura_dh == 0:
            impacto += (
                f" Hito de referencia del programa: «{hito.nombre}» "
                f"({hito.fecha})."
            )
        return ContextoObra(
            obra=self.config.nombre,
            obra_ficticia=self.config.ficticio,
            fecha_corte=self.config.fecha_corte,
            spi_corte=self.config.spi_corte,
            unidad=unit_id,
            piso=piso,
            actividad=ActividadGantt(
                edt=act.edt,
                nombre=act.nombre,
                inicio=act.inicio,
                fin=act.fin,
                holgura_dh=act.holgura_dh,
                ruta_critica=act.critica,
                avance_plan_pct=act.avance_plan_pct,
                avance_real_pct=act.avance_real_pct,
            ),
            hito_siguiente=hito,
            partida=partida,
            impacto=impacto,
        )

    @staticmethod
    def impacto_opcion(
        contexto: ContextoObra,
        option_id: str,
        titulo: str,
        inicio: str,
        termino: str,
        superficie_m2: float | None,
    ) -> ImpactoOpcion:
        dias = _dias_habiles(inicio, termino)
        holgura = contexto.actividad.holgura_dh
        inicio_local = datetime.fromisoformat(inicio).date()
        en_programa = (
            date.fromisoformat(contexto.actividad.inicio) <= inicio_local
            <= date.fromisoformat(contexto.actividad.fin)
            and (not contexto.hito_siguiente
                 or inicio_local < date.fromisoformat(contexto.hito_siguiente.fecha))
        )
        atraso = max(0, dias - holgura) if en_programa else None
        if atraso is None:
            texto = f"{titulo}: inicio fuera del periodo de la actividad. Impacto en plazo sin estimar."
        elif atraso == 0:
            texto = f"{titulo}: ocupa {dias} día(s) hábil(es), cabe en la holgura de {holgura} días hábiles."
        else:
            destino = (
                f"«{contexto.hito_siguiente.nombre}»"
                if contexto.hito_siguiente
                else "el término de la actividad"
            )
            texto = (
                f"{titulo}: ocupa {dias} día(s) hábil(es); riesgo de correr {destino} "
                f"hasta {atraso} día(s) hábil(es)."
            )
        valor = None
        if superficie_m2 and contexto.partida and contexto.partida.unidad == "m2":
            valor = int(math.ceil(superficie_m2 * contexto.partida.pu_clp))
            texto += (
                f" Esa superficie ({superficie_m2:g} m²) vale {_fmt_clp(valor)} a precio del "
                f"contrato (partida {contexto.partida.codigo})."
            )
        return ImpactoOpcion(
            option_id=option_id,
            dias_obra=dias,
            cabe_en_holgura=None if atraso is None else atraso == 0,
            atraso_potencial_dh=atraso,
            superficie_m2=superficie_m2,
            valor_contrato_superficie_clp=valor,
            texto=texto,
        )
