from fastapi.testclient import TestClient

from aguila.backend import access
from aguila.backend.app import AppSettings, create_app, DEFAULT_SITE_ID


def client_for(tmp_path, development=False):
    settings = AppSettings(db_path=tmp_path/"unit.db", evidence_dir=tmp_path/"photos",
                           seed_on_startup=False, development=development, offline_mode=False)
    return TestClient(create_app(settings), base_url="https://testserver")


def test_retries_and_sites(tmp_path):
    with client_for(tmp_path, development=True) as client:
        for i, site in enumerate([DEFAULT_SITE_ID, "OTHER"]):
            sid = f"session_{i}"
            session = client.post("/api/v1/sessions", json={
                "session_id": sid, "site_id": site, "unit_id": "101", "room_codes": ["BANO_PRINCIPAL"]
            }).json()
            url = "/api/v1/sessions/" + sid
            ctrl = session["controls"][0]["instance_id"]
            assert client.post(f"{url}/controls/{ctrl}/evaluate", data={
                "op_id": f"eval_{i}", "outcome": "OBSERVED", "inspector_text": "Anomalía"
            }).status_code == 201
            opts = {"op_id": "op_report"}
            first = client.post(url+"/reports", json=opts)
            assert first.status_code == 201
            assert first.json()["delivery_status"] == ("LOCAL_ONLY" if i == 0 else "PENDING_RECIPIENT")
            retry = client.post(url+"/reports", json=opts)
            assert retry.status_code == 200 and retry.json() == first.json()
            assert client.post(url+"/reports", json={**opts, "actor_id": "otro"}).status_code == 409
            assert client.post(url+"/reports", json={"op_id": "next"}).json()["version_no"] == 2
        for site in [DEFAULT_SITE_ID, "OTHER", "EMPTY"]:
            box = client.get("/api/v1/manager/inbox", params={"site_id": site}).json()
            assert box["pending_review_count"] == (0 if site == "EMPTY" else 1)
            assert box["reports_count"] == (0 if site == "EMPTY" else 2)
            for key in ["pending_observations", "site_assignments", "reports"]:
                assert all(item["site_id"] == site for item in box[key])


def test_server_role_and_site(tmp_path, monkeypatch):
    metadata = {"aguila_role": "INSPECTOR", "site_id": DEFAULT_SITE_ID}

    async def identity(path, token):
        assert path == "user" and token == "sample"
        return {"id": "verified-user", "app_metadata": metadata}

    monkeypatch.setattr(access, "provider", identity)
    with client_for(tmp_path) as client:
        inbox = "/api/v1/manager/inbox"
        assert client.get(inbox).status_code == 401
        assert client.get("/api/v1/evidence/sample.jpg").status_code == 401
        client.cookies.set(access.COOKIE, "sample")
        assert client.get(inbox, headers={"X-Actor-Role": "SITE_MANAGER"}).status_code == 403
        assert client.post("/api/v1/sessions", json={"site_id":"OTHER","unit_id":"101"}).status_code == 403
        snap = client.post("/api/v1/sessions", json={"unit_id":"101","inspector_id":"other"}).json()
        assert snap["session"]["inspector_id"] == "verified-user"
        metadata["aguila_role"] = "SITE_MANAGER"
        assert client.get(inbox).status_code == 200
        assert client.get(inbox+"?site_id=OTHER").status_code == 403
        assert client.post("/api/v1/sessions", json={"unit_id":"101"}).status_code == 403
        metadata["aguila_role"] = "SUBCONTRACTOR"
        assert client.get(inbox).status_code == 403
        metadata.update(aguila_role="SITE_MANAGER", site_id="OTHER")
        assert client.get(inbox).status_code == 403
