from collections import Counter

import pytest
from fastapi.testclient import TestClient

from aguila.backend.app import AppSettings, create_app


SESSIONS = "/api/v1/sessions"
SESSION = f"{SESSIONS}/ses_plan"


@pytest.fixture
def client(tmp_path):
    settings = AppSettings(
        db_path=tmp_path / "a.db",
        evidence_dir=tmp_path / "ev",
        development=True,
        seed_on_startup=False,
    )
    with TestClient(create_app(settings)) as api:
        yield api


@pytest.fixture
def payload():
    return {
        "session_id": "ses_plan",
        "unit_id": "101",
        "plan": {
            "filename": "demo.pdf",
            "revision": "A",
            "sha256": "a" * 64,
            "confirmed": True,
            "protocol_version": "1.0.0",
            "rooms": [
                {"label": "Dormitorio 1", "page": 1, "room_code": "DORMITORIO_ESTAR"},
                {"label": "Dormitorio 2", "page": 2, "room_code": "DORMITORIO_ESTAR"},
                {"label": "Cocina", "page": 2, "room_code": "COCINA"},
            ],
        },
    }


def assert_scope(body, plan):
    assert body["session"]["plan"] == plan
    assert body["metrics"]["applicable_a"] == 4
    controls = body["controls"]
    assert Counter((c["room_label"], c["room_code"]) for c in controls) == {
        ("Dormitorio 1", "DORMITORIO_ESTAR"): 1,
        ("Dormitorio 2", "DORMITORIO_ESTAR"): 1,
        ("Cocina", "COCINA"): 2,
    }
    instances = {c["instance_id"]: c["room_label"] for c in controls}
    assert len(instances) == 4
    assert all(instances)
    return instances


def test_plan_scope_persists_and_replays_with_stable_instances(client, payload):
    created = client.post(SESSIONS, json=payload)
    assert created.status_code == 201, created.text
    instances = assert_scope(created.json(), payload["plan"])

    saved = client.get(SESSION)
    assert saved.status_code == 200, saved.text
    assert assert_scope(saved.json(), payload["plan"]) == instances

    replay = client.post(SESSIONS, json=payload)
    assert replay.status_code == 200, replay.text
    assert assert_scope(replay.json(), payload["plan"]) == instances


def test_revision_conflict_preserves_original_plan(client, payload):
    assert client.post(SESSIONS, json=payload).status_code == 201
    revised = {**payload, "plan": {**payload["plan"], "revision": "B"}}
    response = client.post(SESSIONS, json=revised)
    assert response.status_code == 409, response.text
    assert_scope(client.get(SESSION).json(), payload["plan"])


def test_report_includes_confirmed_plan(client, payload):
    assert client.post(SESSIONS, json=payload).status_code == 201
    report = client.post(f"{SESSION}/reports", json={})
    assert report.is_success, report.text
    assert report.json()["plan"] == payload["plan"]


@pytest.mark.parametrize(
    "changes",
    [
        {"confirmed": False},
        {"rooms": []},
        {"rooms": [{"label": "Cocina", "page": 2, "room_code": "UNKNOWN"}]},
    ],
    ids=["unconfirmed", "empty-rooms", "unknown-room-code"],
)
def test_invalid_plan_is_rejected(client, payload, changes):
    payload["plan"].update(changes)
    response = client.post(SESSIONS, json=payload)
    assert response.status_code == 422, response.text
