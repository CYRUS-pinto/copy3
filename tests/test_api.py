from fastapi.testclient import TestClient
from src.api.server import app

client = TestClient(app)

def test_api_ingress(monkeypatch):
    monkeypatch.setattr("src.api.server._safe_read", lambda m: {"status": "SUCCESS"})
    response = client.get("/api/state/1_triage")
    assert response.status_code == 200
    assert response.json()["status"] == "SUCCESS"

def test_api_scan(monkeypatch):
    monkeypatch.setattr("src.api.server._safe_read", lambda m: {"status": "SUCCESS"})
    response = client.get("/api/state/2_consensus")
    assert response.status_code == 200
    assert response.json()["status"] == "SUCCESS"

def test_api_hitl_payload(monkeypatch):
    monkeypatch.setattr("src.api.server._safe_read", lambda m: {"status": "SUCCESS"})
    response = client.get("/api/hitl-payload")
    assert response.status_code == 200
    assert response.json()["status"] == "SUCCESS"

def test_api_hitl_decision(monkeypatch, tmp_path):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    response = client.post("/api/hitl-decision", json={"decision": "ACCEPT"})
    assert response.status_code == 200
    assert response.json()["status"] == "SUCCESS"
    import json
    with open(tmp_path / "5_decision.json", "r") as f:
        d = json.load(f)
    assert d["decision"] == "ACCEPT"

def test_api_hitl_decision_error(monkeypatch):
    def mock_write(*args, **kwargs):
        raise Exception("disk error")
    monkeypatch.setattr("src.utils.state.write_state", mock_write)
    response = client.post("/api/hitl-decision", json={"decision": "REJECT"})
    assert response.status_code == 200
    assert response.json()["status"] == "ERROR"
    assert "disk error" in response.json()["reason"]
