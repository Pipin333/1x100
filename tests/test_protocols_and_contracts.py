"""Pruebas de carga y validación de protocolos CChC y contratos activos."""

from __future__ import annotations

from pathlib import Path

from aguila.domain.loaders import (
    find_step,
    load_inspection_protocols,
    load_subcontractor_contracts,
    match_contract_for_specialty,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_protocols_and_contracts_load_and_match() -> None:
    """Valida YAML reales y el cruce automático entre paso y contrato."""
    proto_res = load_inspection_protocols(REPO_ROOT / "config" / "inspection_protocols.yaml")
    cont_res = load_subcontractor_contracts(REPO_ROOT / "config" / "subcontractor_contracts.yaml")
    assert proto_res.is_valid and proto_res.value is not None
    assert cont_res.is_valid and cont_res.value is not None

    step = find_step(proto_res.value, "BANO_PRINCIPAL", "CERAMICA_ADHERENCIA")
    assert step is not None
    assert step.capture_mode == "AUDIO_TAP_AND_PHOTO"
    contract = match_contract_for_specialty(cont_res.value, step.specialty)
    assert contract is not None
    assert contract.contract_code == "CT-2026-014"
    assert "4.2" in contract.clause_ref


def test_missing_or_invalid_yaml_reports_explicit_errors(tmp_path: Path) -> None:
    """Asegura que nunca se improvisan protocolos ni cláusulas si falla el YAML."""
    missing_p = load_inspection_protocols(tmp_path / "missing.yaml")
    assert not missing_p.is_valid
    assert missing_p.errors

    bad_c = tmp_path / "bad_contracts.yaml"
    bad_c.write_text("contracts_version: 1\ncontracts: []\n", encoding="utf-8")
    invalid_c = load_subcontractor_contracts(bad_c)
    assert not invalid_c.is_valid
    assert invalid_c.errors
