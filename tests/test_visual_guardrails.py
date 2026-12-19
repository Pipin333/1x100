"""Regression tests for the distinction between usable evidence and conformity."""
import io
import json

import httpx
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from aguila.backend.app import AppSettings, create_app
from aguila.domain.evidence import evaluate_photo_quality


def _jpeg(size=(320, 240), flat=False):
    im = Image.new("RGB", size, (120, 120, 120))
    if not flat:
        draw = ImageDraw.Draw(im)
        for x in range(0, size[0], 10):
            for y in range(0, size[1], 10):
                draw.rectangle((x, y, x+9, y+9), fill=(20,20,20) if (x+y)//10%2 else (230,230,230))
    buf = io.BytesIO()
    im.save(buf, format="JPEG")
    return buf.getvalue()


def _client(tmp_path, monkeypatch, remote=False):
    monkeypatch.setenv("VLM_DRY_RUN", "false" if remote else "true")
    if remote:
        monkeypatch.setenv("AGUILA_INFERENCE_URL", "http://fake-node")
        monkeypatch.setenv("AGUILA_VLM_MODEL", "team-selected-test-model")
    return TestClient(create_app(AppSettings(development=True, db_path=tmp_path/"guard.db",
        evidence_dir=tmp_path/"evidence", seed_on_startup=False)))


def _control(client, step):
    snap = client.post("/api/v1/sessions", json={"session_id":"ses_guard_test","unit_id":"D-101"}).json()
    control = next(c for c in snap["controls"] if c["step_code"] == step)
    return f"/api/v1/sessions/ses_guard_test/controls/{control['instance_id']}/evaluate"


def _submit(client, url, op, **fields):
    return client.post(url, data={"op_id":op,"outcome":"CONFORMANT",**fields},
        files={"photo":("photo.jpg",_jpeg(),"image/jpeg")})


def test_tiny_sharp_image_and_flat_are_rejected():
    assert not evaluate_photo_quality(_jpeg((100, 100))).is_acceptable
    assert not evaluate_photo_quality(_jpeg(flat=True)).is_acceptable
    assert evaluate_photo_quality(_jpeg()).is_acceptable


def test_technical_quality_never_implies_conformity(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    url = _control(client, "SELLO_SILICONA_TINA")
    r = _submit(client, url, "op_guard_01")
    assert r.status_code == 201
    assert r.json()["control"]["control_state"] == "INCOMPLETE"
    assert r.json()["conformity_blockers"]
    assert r.json()["metrics"]["conformant_c"] == 0
    r = _submit(client, url, "op_guard_02", physical_confirmed="true")
    assert r.json()["control"]["control_state"] == "CONFORMANT"
    assert r.json()["visual_assessment"]["source"] == "NOT_EVALUATED"


def test_missing_bad_measurement_blocks_even_with_manual_attestation(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    url = _control(client, "DIFERENCIAL_Y_ROTULACION")
    r = _submit(client, url, "op_guard_03", physical_confirmed="true")
    assert r.json()["control"]["control_state"] == "INCOMPLETE"
    r = _submit(client, url, "op_guard_04", physical_confirmed="true",
                normative_inputs=json.dumps({"RIC-E03":{"aplica":True,"valores":{"sensibilidad_ma":99}}}))
    assert r.json()["control"]["control_state"] == "INCOMPLETE"
    assert any("RIC-E03" in b for b in r.json()["conformity_blockers"])


def test_remote_uses_image_and_step_rules_but_abstains_for_wrong_object(tmp_path, monkeypatch):
    # Simulated inference: verify that bytes and the real retrieved rule reach the node.
    original = httpx.AsyncClient
    def handle(request):
        body = json.loads(request.content)
        assert body["messages"][1]["images"][0]
        context = json.loads(body["messages"][1]["content"])
        assert any(r["rule_id"] == "CDT-SEL-01" for r in context["reglas_de_referencia"])
        return httpx.Response(200, json={"message":{"content":json.dumps({
            "status":"NOT_EVALUABLE","summary":"No se ve el sello.","rule_ids":["CDT-SEL-01"]
        })}})
    def fake_async_client(*args, **kwargs):
        return original(transport=httpx.MockTransport(handle))
    monkeypatch.setattr(httpx, "AsyncClient", fake_async_client)
    client = _client(tmp_path, monkeypatch, remote=True)
    url = _control(client, "SELLO_SILICONA_TINA")
    r = _submit(client, url, "op_guard_05", physical_confirmed="true")
    assert r.json()["visual_assessment"]["status"] == "NOT_EVALUABLE"
    assert r.json()["control"]["control_state"] == "INCOMPLETE"


def test_remote_missing_config_is_not_manual_approval(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, remote=True)
    # Create a second app after removing model selection.
    monkeypatch.delenv("AGUILA_VLM_MODEL")
    client = TestClient(create_app(AppSettings(development=True, db_path=tmp_path/"missing.db",
        evidence_dir=tmp_path/"missing_ev", seed_on_startup=False)))
    r = _submit(client, _control(client, "SELLO_SILICONA_TINA"), "op_guard_06", physical_confirmed="true")
    assert r.json()["visual_assessment"]["status"] == "NOT_EVALUABLE"
    assert r.json()["control"]["control_state"] == "INCOMPLETE"


def test_rejected_photo_can_be_replaced_after_sync(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    url = _control(client, "SELLO_SILICONA_TINA")
    r = client.post(url, data={"op_id":"op_guard_bad","outcome":"CONFORMANT","physical_confirmed":"true"},
                    files={"photo":("blur.jpg",_jpeg(flat=True),"image/jpeg")})
    assert r.status_code == 201
    assert r.json()["control"]["control_state"] == "INCOMPLETE"
    assert r.json()["photo_quality"]["is_acceptable"] is False
    assert "PHOTO" not in r.json()["control"]["provided_evidence"]
    assert _submit(client, url, "op_guard_retake", physical_confirmed="true").json()["control"]["control_state"] == "CONFORMANT"


def test_fake_vision_result_with_invented_rule_cannot_approve(tmp_path, monkeypatch):
    original = httpx.AsyncClient
    def handle(request):
        return httpx.Response(200, json={"message":{"content":json.dumps({
            "status":"VISIBLE_NO_FINDING","summary":"Todo correcto","rule_ids":["INVENTADA"]
        })}})
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: original(transport=httpx.MockTransport(handle)))
    client = _client(tmp_path, monkeypatch, remote=True)
    r = _submit(client, _control(client, "SELLO_SILICONA_TINA"), "op_guard_07", physical_confirmed="true")
    assert r.json()["visual_assessment"]["status"] == "NOT_EVALUABLE"
    assert r.json()["control"]["control_state"] == "INCOMPLETE"


def test_user_finding_with_bad_photo_keeps_record_pending(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    url = _control(client, "SELLO_SILICONA_TINA")
    r = client.post(url, data={"op_id":"op_guard_finding","outcome":"OBSERVED","inspector_text":"Sello discontinuo."},
                    files={"photo":("blur.jpg",_jpeg(flat=True),"image/jpeg")})
    assert r.status_code == 201
    assert r.json()["observation"]["evidence_pending"]
    assert r.json()["control"]["control_state"] == "INCOMPLETE"
    assert "PHOTO" not in r.json()["control"]["provided_evidence"]
