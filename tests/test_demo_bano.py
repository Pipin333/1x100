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
