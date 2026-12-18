"""Cargadores validados de protocolos CChC y contratos activos."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from aguila.domain.models import (
    ContractsConfig,
    InspectionProtocolsConfig,
    InspectionStepDefinition,
    Specialty,
    SubcontractorContract,
)


@dataclass(frozen=True)
class LoadResult:
    """Resultado explícito de carga YAML sin valores improvisados."""

    value: Any | None
    errors: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Indica si el archivo cargó y validó sin errores."""
        return self.value is not None and not self.errors


def load_inspection_protocols(path: Path) -> LoadResult:
    """Carga y valida ``config/inspection_protocols.yaml``."""
    if not path.exists():
        return LoadResult(value=None, errors=[f"Archivo de protocolos no encontrado: {path}"])
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return LoadResult(value=None, errors=[f"Error leyendo protocolos YAML: {exc}"])
    try:
        config = InspectionProtocolsConfig.model_validate(raw)
    except ValidationError as exc:
        return LoadResult(value=None, errors=[f"Esquema inválido en protocolos: {exc}"])
    return LoadResult(value=config, errors=[])


def load_subcontractor_contracts(path: Path) -> LoadResult:
    """Carga y valida ``config/subcontractor_contracts.yaml``."""
    if not path.exists():
        return LoadResult(value=None, errors=[f"Archivo de contratos no encontrado: {path}"])
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return LoadResult(value=None, errors=[f"Error leyendo contratos YAML: {exc}"])
    try:
        config = ContractsConfig.model_validate(raw)
    except ValidationError as exc:
        return LoadResult(value=None, errors=[f"Esquema inválido en contratos: {exc}"])
    return LoadResult(value=config, errors=[])


def find_step(
    protocols: InspectionProtocolsConfig,
    room_code: str,
    step_code: str,
) -> InspectionStepDefinition | None:
    """Localiza un paso de inspección dentro de un recinto."""
    room = protocols.rooms.get(room_code)
    if room is None:
        return None
    for step in room.steps:
        if step.step_code == step_code:
            return step
    return None


def match_contract_for_specialty(
    contracts: ContractsConfig,
    specialty: Specialty,
) -> SubcontractorContract | None:
    """Encuentra el contrato activo que cubre una especialidad dada."""
    for contract in contracts.contracts:
        if specialty in contract.specialties:
            return contract
    return None
