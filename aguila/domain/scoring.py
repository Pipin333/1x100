"""Cálculo determinista y auditable del Índice de Recontratación con certeza N."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from aguila.domain.models import (
    CertaintyLevel,
    ObservationRecord,
    RehireRecommendation,
    SubcontractorContract,
    SubcontractorScorecard,
)


def _parse_iso(value: str) -> datetime:
    """Convierte ISO-8601 a datetime con zona horaria."""
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class SubcontractorReliabilityScorer:
    """Evalúa desempeño contractual y nivel de certeza estadística por muestra ``N``."""

    def evaluate(
        self,
        contract: SubcontractorContract,
        inspected_units: set[str],
        observations: list[ObservationRecord],
        now_dt: datetime | None = None,
    ) -> SubcontractorScorecard:
        """Calcula scorecard trazable para un subcontratista activo.

        Fórmula auditable:
        ``score = 100 * (0.45 * FTR + 0.30 * SLA + 0.25 * (1 - Reincidencia))``

        Certeza:
        - ``N < 5``  -> ``BAJA`` y ``MUESTRA_INSUFICIENTE`` (evita veto injusto).
        - ``5 <= N < 15`` -> ``MEDIA``.
        - ``N >= 15`` -> ``ALTA``.
        """
        ref_now = now_dt or datetime.now(timezone.utc)
        sample_size_n = len(inspected_units)
        sub_obs = [o for o in observations if o.subcontractor_id == contract.subcontractor_id]

        units_with_obs = {o.unit_id for o in sub_obs}
        if sample_size_n == 0:
            ftr = 1.0 if not sub_obs else 0.0
        else:
            units_clean = max(0, sample_size_n - len(units_with_obs & inspected_units))
            ftr = units_clean / sample_size_n

        # SLA compliance: cerradas en plazo; abiertas vencidas cuentan como incumplidas.
        if not sub_obs:
            sla_rate = 1.0
        else:
            compliant = 0
            evaluated = 0
            for obs in sub_obs:
                created = _parse_iso(obs.created_at)
                if obs.closed_at is not None:
                    elapsed_h = (_parse_iso(obs.closed_at) - created).total_seconds() / 3600.0
                    evaluated += 1
                    if elapsed_h <= obs.sla_hours:
                        compliant += 1
                else:
                    elapsed_h = (ref_now - created).total_seconds() / 3600.0
                    evaluated += 1
                    if elapsed_h <= obs.sla_hours:
                        compliant += 1
            sla_rate = compliant / evaluated if evaluated else 1.0

        # Reincidencia: proporción de observaciones cuyo step_code aparece en >= 2 unidades.
        units_by_step: dict[str, set[str]] = defaultdict(set)
        for obs in sub_obs:
            units_by_step[obs.step_code].add(obs.unit_id)
        if not sub_obs:
            recurrence_rate = 0.0
        else:
            repeated_obs = sum(
                1 for obs in sub_obs if len(units_by_step[obs.step_code]) >= 2
            )
            recurrence_rate = repeated_obs / len(sub_obs)

        raw_score = 100.0 * (0.45 * ftr + 0.30 * sla_rate + 0.25 * (1.0 - recurrence_rate))
        score = round(min(100.0, max(0.0, raw_score)), 1)

        certainty: CertaintyLevel
        recommendation: RehireRecommendation
        if sample_size_n < 5:
            certainty = "BAJA"
            recommendation = "MUESTRA_INSUFICIENTE"
        else:
            certainty = "MEDIA" if sample_size_n < 15 else "ALTA"
            if score >= 80.0:
                recommendation = "RECONTRATAR"
            elif score >= 60.0:
                recommendation = "CON_CONDICIONES"
            else:
                recommendation = "NO_RECONTRATAR"

        open_obs = [o for o in sub_obs if o.status != "VERIFIED_CLOSED"]
        open_critical = [o for o in open_obs if o.severity == "CRITICAL"]
        suggested_retention = (
            round(contract.payment_state_ref_clp * (contract.retention_pct / 100.0))
            if open_obs
            else 0
        )

        if recommendation == "MUESTRA_INSUFICIENTE":
            rationale = (
                f"Muestra insuficiente (N={sample_size_n} < 5): no se emite veto "
                "ni recomendación definitiva de recontratación."
            )
        elif recommendation == "NO_RECONTRATAR":
            rationale = (
                f"Score {score}/100 (certeza {certainty}, N={sample_size_n}): "
                f"FTR {ftr*100:.0f}%, SLA {sla_rate*100:.0f}%, reincidencia {recurrence_rate*100:.0f}%."
            )
        elif recommendation == "CON_CONDICIONES":
            rationale = (
                f"Score {score}/100 (certeza {certainty}, N={sample_size_n}): "
                "requiere refuerzo de control de calidad antes de nueva adjudicación."
            )
        else:
            rationale = (
                f"Score {score}/100 (certeza {certainty}, N={sample_size_n}): "
                "cumplimiento sólido en primeras entregas y plazos contractuales."
            )
        if suggested_retention > 0:
            rationale += (
                f" Retención sugerida CLP {suggested_retention:,} "
                f"({contract.retention_pct:.1f}%, {contract.clause_ref})."
            ).replace(",", ".")

        return SubcontractorScorecard(
            subcontractor_id=contract.subcontractor_id,
            company_name=contract.company_name,
            contract_code=contract.contract_code,
            clause_ref=contract.clause_ref,
            sample_size_n=sample_size_n,
            total_observations=len(sub_obs),
            open_observations=len(open_obs),
            open_critical_observations=len(open_critical),
            first_time_right_rate=round(ftr, 3),
            sla_compliance_rate=round(sla_rate, 3),
            recurrence_rate=round(recurrence_rate, 3),
            score=score,
            certainty_level=certainty,
            recommendation=recommendation,
            suggested_retention_clp=suggested_retention,
            retention_pct=contract.retention_pct,
            rationale=rationale,
        )
