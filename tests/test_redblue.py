import pytest
import os
import json
from src.redblue.exploit_gen import generate_exploits
from src.redblue.patch_gen import generate_patches
from src.redblue.state_writer import save_redblue_results

def get_mock_scan(*args, **kwargs):
    return {
        "status": "SUCCESS",
        "findings": [
            {
                "filename": "vuln.py",
                "vulnerabilities": [
                    {"vuln": "Injection"}
                ]
            }
        ]
    }

def test_generate_exploits_success(monkeypatch):
    monkeypatch.setattr("src.redblue.exploit_gen.read_state", get_mock_scan)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    
    res = generate_exploits()
    assert len(res) == 1
    assert res[0]["filename"] == "vuln.py"
    assert len(res[0]["exploits"]) == 1
    assert "Fallback exploit" in res[0]["exploits"][0]["exploit_code"]

def test_generate_exploits_with_api_key(monkeypatch):
    monkeypatch.setattr("src.redblue.exploit_gen.read_state", get_mock_scan)
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    
    class MockLLM:
        def invoke(self, p):
            class Resp:
                content = "print('exploit')"
            return Resp()
    monkeypatch.setattr("src.redblue.exploit_gen.ChatOpenAI", lambda *args, **kwargs: MockLLM())
    
    res = generate_exploits()
    assert len(res) == 1
    assert res[0]["exploits"][0]["exploit_code"] == "print('exploit')"

def test_generate_exploits_api_error(monkeypatch):
    monkeypatch.setattr("src.redblue.exploit_gen.read_state", get_mock_scan)
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    
    class MockLLM:
        def invoke(self, p):
            raise Exception("API crash")
    monkeypatch.setattr("src.redblue.exploit_gen.ChatOpenAI", lambda *args, **kwargs: MockLLM())
    
    res = generate_exploits()
    assert len(res) == 0

def test_generate_exploits_scan_error(monkeypatch):
    monkeypatch.setattr("src.redblue.exploit_gen.read_state", lambda m: {"status": "ERROR", "reason": "foo"})
    errors = []
    monkeypatch.setattr("src.redblue.exploit_gen.write_error", lambda m, r: errors.append(r))
    res = generate_exploits()
    assert res == []
    assert len(errors) == 1

def test_generate_exploits_exception(monkeypatch):
    def bad_read(*args, **kwargs):
        raise Exception("Oops")
    monkeypatch.setattr("src.redblue.exploit_gen.read_state", bad_read)
    errors = []
    monkeypatch.setattr("src.redblue.exploit_gen.write_error", lambda m, r: errors.append(r))
    res = generate_exploits()
    assert res == []
    assert len(errors) == 1

def test_generate_patches_success(monkeypatch):
    monkeypatch.setattr("src.redblue.patch_gen.read_state", get_mock_scan)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    
    res = generate_patches()
    assert len(res) == 1
    assert res[0]["filename"] == "vuln.py"
    assert len(res[0]["patches"]) == 1
    assert "Fallback patch" in res[0]["patches"][0]["patch_code"]

def test_generate_patches_with_api_key(monkeypatch):
    monkeypatch.setattr("src.redblue.patch_gen.read_state", get_mock_scan)
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    
    class MockLLM:
        def invoke(self, p):
            class Resp:
                content = "print('patch')"
            return Resp()
    monkeypatch.setattr("src.redblue.patch_gen.ChatOpenAI", lambda *args, **kwargs: MockLLM())
    
    res = generate_patches()
    assert len(res) == 1
    assert res[0]["patches"][0]["patch_code"] == "print('patch')"

def test_generate_patches_api_error(monkeypatch):
    monkeypatch.setattr("src.redblue.patch_gen.read_state", get_mock_scan)
    monkeypatch.setenv("OPENAI_API_KEY", "dummy")
    
    class MockLLM:
        def invoke(self, p):
            raise Exception("API crash")
    monkeypatch.setattr("src.redblue.patch_gen.ChatOpenAI", lambda *args, **kwargs: MockLLM())
    
    res = generate_patches()
    assert len(res) == 0

def test_generate_patches_scan_error(monkeypatch):
    monkeypatch.setattr("src.redblue.patch_gen.read_state", lambda m: {"status": "ERROR", "reason": "foo"})
    res = generate_patches()
    assert res == []

def test_generate_patches_exception(monkeypatch):
    def bad_read(*args, **kwargs):
        raise Exception("Oops")
    monkeypatch.setattr("src.redblue.patch_gen.read_state", bad_read)
    errors = []
    monkeypatch.setattr("src.redblue.patch_gen.write_error", lambda m, r: errors.append(r))
    res = generate_patches()
    assert res == []
    assert len(errors) == 1

def test_save_redblue_results(monkeypatch, tmp_path):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    save_redblue_results([{"a": 1}], [{"b": 2}])
    f = tmp_path / "redblue.json"
    assert f.exists()
    d = json.loads(f.read_text())
    assert d["status"] == "SUCCESS"
    assert d["total_red_files"] == 1
    assert d["total_blue_files"] == 1

def test_save_redblue_results_exception(monkeypatch):
    errors = []
    monkeypatch.setattr("src.redblue.state_writer.write_error", lambda m, r: errors.append(r))
    def mock_write(*args, **kwargs): raise Exception("crash")
    monkeypatch.setattr("src.redblue.state_writer.write_state", mock_write)
    save_redblue_results([], [])
    assert len(errors) == 1
