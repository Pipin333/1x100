"""Constructor del Acta de Recepción, Retenciones y Ranking de Recontratación."""

from __future__ import annotations

from datetime import datetime, timezone

from aguila.backend.storage import AguilaV2Storage
from aguila.domain.models import (
    ContractsConfig,
    InspectionProtocolsConfig,
    ReceptionReport,
)
from aguila.domain.scoring import SubcontractorReliabilityScorer


class ReceptionReportBuilder:
    """Consolida aptitud de unidades, retenciones sugeridas y scorecards."""

    def __init__(
        self,
        storage: AguilaV2Storage,
        protocols: InspectionProtocolsConfig,
        contracts: ContractsConfig,
    ) -> None:
        """Inicializa el constructor de actas."""
        self.storage = storage
        self.protocols = protocols
        self.contracts = contracts
        self.scorer = SubcontractorReliabilityScorer()

    def build(
        self,
        unit_filter: str | None = None,
        now_dt: datetime | None = None,
    ) -> ReceptionReport:
        """Construye el acta ejecutiva trazable a evidencia y cláusulas."""
        units = self.storage.list_unit_summaries(unit_filter=unit_filter)
        all_obs = self.storage.list_observations(include_seed=True)
        open_obs = [
            o
            for o in all_obs
            if o.status != "VERIFIED_CLOSED"
            and (unit_filter is None or o.unit_id == unit_filter)
        ]
        grouped_units = self.storage.list_inspected_units_by_subcontractor()
        scorecards = [
            self.scorer.evaluate(
                contract=contract,
                inspected_units=grouped_units.get(contract.subcontractor_id, set()),
                observations=all_obs,
                now_dt=now_dt,
            )
            for contract in self.contracts.contracts
        ]
        total_retention = sum(s.suggested_retention_clp for s in scorecards)

        return ReceptionReport(
            generated_at=datetime.now(timezone.utc).isoformat(),
            project_name=self.protocols.project_name,
            protocol_version=self.protocols.protocol_version,
            contracts_version=self.contracts.contracts_version,
            unit_filter=unit_filter,
            units=units,
            open_observations=open_obs,
            scorecards=scorecards,
            total_suggested_retention_clp=total_retention,
            phase_2_drone_roadmap=[
                "Obra gruesa: vuelos periódicos autorizados (DGAC DAN 151) para avance diario/semanal y estados de pago.",
                "Inspección exterior final: revisión de fachadas, techumbres, sellos exteriores y terrazas en altura.",
                "Instrumentación complementaria: termografía para humedad y puentes térmicos sobre el mismo motor contractual.",
            ],
        )
