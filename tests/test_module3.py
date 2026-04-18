import pytest
import os
import json
from src.redblue.red_team import generate_exploit
from src.redblue.blue_team import generate_patch
from src.redblue.hitl_trigger import launch_hitl

def mock_read_consensus_success(*args, **kwargs):
    return {
        "status": "SUCCESS",
        "top_severity": "CRITICAL",
        "findings": [
            {"vuln_type": "SQL Injection", "snippet": "sql code", "confidence": 0.95}
        ]
    }

def mock_read_consensus_pass(*args, **kwargs):
    return {
        "status": "SUCCESS",
        "top_severity": "PASS",
        "findings": []
    }

@pytest.fixture(autouse=True)
def setup_dirs(tmp_path):
    os.makedirs(".zenith_state", exist_ok=True)

def test_generate_exploit_success(monkeypatch):
    monkeypatch.setattr("src.redblue.red_team.read_state", mock_read_consensus_success)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    
    generate_exploit()
    assert os.path.exists(".zenith_state/3_exploit.py")
    with open(".zenith_state/3_exploit.py", "r", encoding="utf-8") as f:
        content = f.read()
    assert "Fallback PoC Exploit" in content

def test_generate_exploit_skip_pass(monkeypatch):
    monkeypatch.setattr("src.redblue.red_team.read_state", mock_read_consensus_pass)
    # Remove to check if it doesn't write
    if os.path.exists(".zenith_state/3_exploit.py"):
        os.remove(".zenith_state/3_exploit.py")
    generate_exploit()
    assert not os.path.exists(".zenith_state/3_exploit.py")

def test_generate_exploit_with_api(monkeypatch):
    monkeypatch.setattr("src.redblue.red_team.read_state", mock_read_consensus_success)
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    class MockLLM:
        def invoke(self, p):
            class Resp: content = "print('exploit mocked')"
            return Resp()
    monkeypatch.setattr("src.redblue.red_team.ChatOpenAI", lambda *args, **kwargs: MockLLM())
    
    generate_exploit()
    with open(".zenith_state/3_exploit.py", "r", encoding="utf-8") as f:
        assert "print('exploit mocked')" in f.read()

def test_generate_patch_success(monkeypatch):
    monkeypatch.setattr("src.redblue.blue_team.read_state", mock_read_consensus_success)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with open(".zenith_state/3_exploit.py", "w", encoding="utf-8") as f: f.write("exploit code")
    
    generate_patch()
    assert os.path.exists(".zenith_state/3_patch.py")
    with open(".zenith_state/3_patch.py", "r", encoding="utf-8") as f:
        assert "Fallback Secure Patch" in f.read()

def test_generate_patch_skip_pass(monkeypatch):
    monkeypatch.setattr("src.redblue.blue_team.read_state", mock_read_consensus_pass)
    if os.path.exists(".zenith_state/3_patch.py"): os.remove(".zenith_state/3_patch.py")
    generate_patch()
    assert not os.path.exists(".zenith_state/3_patch.py")

def test_generate_patch_with_api(monkeypatch):
    monkeypatch.setattr("src.redblue.blue_team.read_state", mock_read_consensus_success)
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    class MockLLM:
        def invoke(self, p):
            class Resp: content = "print('patch mocked')"
            return Resp()
    monkeypatch.setattr("src.redblue.blue_team.ChatOpenAI", lambda *args, **kwargs: MockLLM())
    
    generate_patch()
    with open(".zenith_state/3_patch.py", "r", encoding="utf-8") as f:
        assert "print('patch mocked')" in f.read()

def test_hitl_trigger(monkeypatch):
    monkeypatch.setattr("src.redblue.hitl_trigger.read_state", mock_read_consensus_success)
    # mock webbrowser
    triggered = []
    monkeypatch.setattr("src.redblue.hitl_trigger.webbrowser.open", lambda url: triggered.append(url))
    
    launch_hitl()
    
    import json
    with open(".zenith_state/4_hitl_payload.json", "r", encoding="utf-8") as f:
        d = json.load(f)
    assert d["status"] == "SUCCESS"
    assert d["trust_score"] == 95.0
    assert len(triggered) == 1
    assert triggered[0] == "http://localhost:5173"
