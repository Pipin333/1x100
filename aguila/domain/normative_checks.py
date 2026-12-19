"""Entrecruce normativo: contrasta lo medido en terreno con las reglas en borrador.

El resultado es siempre una SUGERENCIA del examen normativo de referencia
("cumple", "no cumple" o "requiere revisión"). Nunca es un dictamen: un humano
lo confirma o lo descarta en la bandeja del encargado.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from aguila.domain.loaders import LoadResult
from aguila.domain.normativa_catalog import (
    AVISO_EXAMEN_NORMATIVO,
    ETIQUETA_EXAMEN_NORMATIVO,
    NormativeCatalog,
)

CheckOutcome = Literal["CUMPLE", "NO_CUMPLE", "REQUIERE_REVISION", "NO_APLICA"]
Comparator = Literal["min", "max", "target", "range"]

# Holgura numérica solo para errores de coma flotante, no es una tolerancia de obra.
_EPS = 1e-9
MAX_MEASURE_VALUE = 10_000.0

OUTCOME_LABELS: dict[str, str] = {
    "CUMPLE": "Cumple (sugerido)",
    "NO_CUMPLE": "No cumple (sugerido)",
    "REQUIERE_REVISION": "Requiere revisión",
    "NO_APLICA": "No aplica",
}

_METODO_MOTIVO = {
    "visual": "Regla de verificación visual: la confirma el inspector o un profesional.",
    "documental": "Regla documental: requiere plano, ficha o certificado; no se concluye en terreno.",
    "mixta": "Regla mixta: además de la medida, tiene una parte visual o documental por confirmar.",
}


class MeasureSpec(BaseModel):
    """Valor que el inspector mide e ingresa, con su límite normativo."""

    model_config = ConfigDict(extra="forbid")

    key: str = Field(pattern=r"^[a-z0-9_]{1,40}$")
    label: str = Field(min_length=1)
    unit: str = Field(min_length=1, max_length=8)
    comparator: Comparator
    limit: float
    limit_max: float | None = None

    @model_validator(mode="after")
    def _range_needs_max(self) -> "MeasureSpec":
        if (self.comparator == "range") != (self.limit_max is not None):
            raise ValueError("limit_max va solo con comparator 'range'.")
        if self.limit_max is not None and self.limit_max < self.limit:
            raise ValueError("limit_max debe ser >= limit.")
        return self


class StepRuleCheck(BaseModel):
    """Regla del catálogo aplicable a un paso de inspección."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1)
    guia: str = ""
    parte_visual: str = ""
    measures: list[MeasureSpec] = Field(default_factory=list)


class NormativeChecksConfig(BaseModel):
    """Mapa versionado paso de inspección -> reglas normativas a contrastar."""

    model_config = ConfigDict(extra="forbid")

    checks_version: str = Field(min_length=1)
    steps: dict[str, list[StepRuleCheck]] = Field(default_factory=dict)


class RuleInput(BaseModel):
    """Lo que el inspector informa para una regla: si aplica y sus medidas."""

    model_config = ConfigDict(extra="forbid")

    aplica: bool = True
    valores: dict[str, float | None] = Field(default_factory=dict)


def load_normative_checks(path: Path) -> LoadResult:
    """Carga y valida ``config/normative_checks.yaml``."""
    if not path.exists():
        return LoadResult(value=None, errors=[f"Archivo de entrecruce normativo no encontrado: {path}"])
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return LoadResult(value=None, errors=[f"Error leyendo entrecruce normativo: {exc}"])
    try:
        return LoadResult(value=NormativeChecksConfig.model_validate(raw), errors=[])
    except ValidationError as exc:
        return LoadResult(value=None, errors=[f"Esquema inválido en entrecruce normativo: {exc}"])


def missing_rules(config: NormativeChecksConfig, catalog: NormativeCatalog) -> list[str]:
    """Reglas citadas en el mapa que no existen en el catálogo cargado."""
    return sorted(
        {c.rule_id for checks in config.steps.values() for c in checks if catalog.get(c.rule_id) is None}
    )


def parse_rule_inputs(raw: str | dict[str, Any] | None) -> dict[str, RuleInput]:
    """Valida la entrada del inspector (JSON del formulario). Lanza ValueError si es inválida."""
    if raw in (None, "", {}):
        return {}
    if isinstance(raw, str):
        import json

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON inválido: {exc.msg}") from exc
    else:
        data = raw
    if not isinstance(data, dict):
        raise ValueError("Se esperaba un objeto {regla: {aplica, valores}}.")
    parsed: dict[str, RuleInput] = {}
    for rule_id, value in data.items():
        try:
            parsed[str(rule_id)] = RuleInput.model_validate(value)
        except ValidationError as exc:
            raise ValueError(f"Entrada inválida para {rule_id}: {exc.errors()[0]['msg']}") from exc
        for key, number in parsed[str(rule_id)].valores.items():
            if number is not None and (
                not math.isfinite(number) or number < 0 or number > MAX_MEASURE_VALUE
            ):
                raise ValueError(f"Valor fuera de rango en {rule_id}.{key}.")
    return parsed


def _fmt(value: float) -> str:
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _compare(spec: MeasureSpec, value: float) -> tuple[bool | None, str]:
    lim = _fmt(spec.limit)
    val = _fmt(value)
    if spec.comparator == "min":
        ok = value >= spec.limit - _EPS
        return ok, f"{val} {spec.unit} {'≥' if ok else '<'} mínimo {lim} {spec.unit}"
    if spec.comparator == "max":
        ok = value <= spec.limit + _EPS
        return ok, f"{val} {spec.unit} {'≤' if ok else '>'} máximo {lim} {spec.unit}"
    if spec.comparator == "range" and spec.limit_max is not None:
        top = _fmt(spec.limit_max)
        ok = spec.limit - _EPS <= value <= spec.limit_max + _EPS
        return ok, f"{val} {spec.unit} {'dentro' if ok else 'fuera'} del rango {lim}–{top} {spec.unit}"
    if abs(value - spec.limit) <= _EPS:
        return True, f"{val} {spec.unit} = {lim} {spec.unit}"
    return None, (
        f"{val} {spec.unit} distinto de {lim} {spec.unit}; la norma fija ese valor "
        "sin tolerancia publicada, lo define el revisor"
    )


def step_check_catalog(
    config: NormativeChecksConfig | None,
    catalog: NormativeCatalog,
) -> dict[str, list[dict[str, Any]]]:
    """Reglas por paso, con su texto del catálogo, para mostrarlas en la PWA (también offline)."""
    if config is None:
        return {}
    out: dict[str, list[dict[str, Any]]] = {}
    for step_code, checks in config.steps.items():
        items: list[dict[str, Any]] = []
        for check in checks:
            rule = catalog.get(check.rule_id)
            if rule is None:
                continue
            items.append(
                {
                    "rule_id": rule.rule_id,
                    "revision": rule.revision,
                    "source_id": rule.source_id,
                    "article": rule.article,
                    "metodo": rule.metodo,
                    "aplica_si": rule.aplica_si,
                    "requisito": rule.requisito,
                    "evidencia_requerida": rule.evidencia_requerida,
                    "is_draft": rule.is_draft,
                    "guia": check.guia,
                    "parte_visual": check.parte_visual,
                    "measures": [m.model_dump() for m in check.measures],
                }
            )
        out[step_code] = items
    return out


def evaluate_step(
    config: NormativeChecksConfig | None,
    catalog: NormativeCatalog,
    step_code: str,
    inputs: dict[str, RuleInput] | None = None,
) -> list[dict[str, Any]]:
    """Evalúa cada regla del paso con lo informado. Devuelve sugerencias, nunca dictamen."""
    if config is None:
        return []
    inputs = inputs or {}
    known = {c.rule_id for c in config.steps.get(step_code, [])}
    unknown = sorted(set(inputs) - known)
    if unknown:
        raise ValueError(f"Reglas no aplicables a este paso: {', '.join(unknown)}.")

    results: list[dict[str, Any]] = []
    for check in config.steps.get(step_code, []):
        rule = catalog.get(check.rule_id)
        if rule is None:
            continue
        given = inputs.get(check.rule_id, RuleInput())
        extra = sorted(set(given.valores) - {m.key for m in check.measures})
        if extra:
            raise ValueError(f"Medidas desconocidas para {check.rule_id}: {', '.join(extra)}.")

        measures: list[dict[str, Any]] = []
        any_fail = False
        any_open = False
        for spec in check.measures:
            value = given.valores.get(spec.key) if given.aplica else None
            if value is None:
                ok, detail = None, "Sin medición"
            else:
                ok, detail = _compare(spec, float(value))
            any_fail = any_fail or ok is False
            any_open = any_open or ok is None
            measures.append({**spec.model_dump(), "value": value, "ok": ok, "detail": detail})

        if not given.aplica:
            outcome: CheckOutcome = "NO_APLICA"
            motivo = "El inspector indicó que la regla no aplica a este elemento."
        elif any_fail:
            outcome = "NO_CUMPLE"
            motivo = "; ".join(m["detail"] for m in measures if m["ok"] is False) + "."
        elif rule.metodo != "medicion":
            outcome = "REQUIERE_REVISION"
            motivo = _METODO_MOTIVO.get(rule.metodo, "Requiere revisión de un profesional.")
        elif not measures:
            outcome = "REQUIERE_REVISION"
            motivo = "Sin medidas definidas para contrastar en terreno."
        elif any_open:
            pendientes = [m["label"] for m in measures if m["value"] is None]
            motivo = (
                f"Falta medir: {', '.join(pendientes)}."
                if pendientes
                else "; ".join(m["detail"] for m in measures if m["ok"] is None) + "."
            )
            outcome = "REQUIERE_REVISION"
        elif check.parte_visual:
            outcome = "REQUIERE_REVISION"
            motivo = f"Medidas dentro del requisito; falta verificar: {check.parte_visual}."
        else:
            outcome = "CUMPLE"
            motivo = "Todas las medidas dentro del requisito de la regla en borrador."

        results.append(
            {
                "rule_id": rule.rule_id,
                "revision": rule.revision,
                "source_id": rule.source_id,
                "article": rule.article,
                "metodo": rule.metodo,
                "requisito": rule.requisito,
                "outcome": outcome,
                "outcome_label": OUTCOME_LABELS[outcome],
                "motivo": motivo,
                "measures": measures,
                "is_suggestion": True,
                "is_draft": rule.is_draft,
            }
        )
    return results


def exam_envelope(checks_version: str | None) -> dict[str, Any]:
    """Metadatos comunes que acompañan cualquier resultado del examen."""
    return {
        "label": ETIQUETA_EXAMEN_NORMATIVO,
        "notice": AVISO_EXAMEN_NORMATIVO,
        "checks_version": checks_version,
    }


def summarize(results: list[dict[str, Any]]) -> dict[str, int]:
    """Conteo por resultado, para informes y bandeja."""
    counts = {k: 0 for k in OUTCOME_LABELS}
    for r in results:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    return counts
