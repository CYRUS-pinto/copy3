import pytest
import os
import json
from src.scan.scan_agent import scan_file
from src.scan.parallel import run_parallel_scan, parallel_scan_entry
from src.scan.consensus import reach_consensus
from src.scan.state_writer import save_scan_results

@pytest.mark.asyncio
async def test_scan_file_heuristic():
    file_data = {"filename": "vuln.py", "content": "eval('x')"}
    res = await scan_file("dummy", None, file_data)
    assert len(res) == 1
    assert res[0]["vuln_type"] == "OS Command Injection"

@pytest.mark.asyncio
async def test_scan_file_llm():
    class MockLLM:
        async def ainvoke(self, prompt):
            class Resp:
                content = '[{"line": 1, "vuln_type": "Inj", "severity": "HIGH", "snippet": "foo", "confidence": 0.8}]'
            return Resp()
    file_data = {"filename": "vuln.py", "content": "x"}
    res = await scan_file("gpt4o_agent", MockLLM(), file_data)
    assert len(res) == 1
    assert res[0]["severity"] == "HIGH"
    
@pytest.mark.asyncio
async def test_scan_file_exception():
    # Force exception inside content reading
    res = await scan_file("test", None, None)
    assert res == []

@pytest.mark.asyncio
async def test_run_parallel_scan(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    file_data = [{"filename": "vuln.py", "content": "eval('x')"}]
    res = await run_parallel_scan(file_data)
    # 3 agents run heuristically -> 3 findings
    assert len(res) == 3

def test_parallel_scan_entry_success(monkeypatch):
    monkeypatch.setattr("src.scan.parallel.read_state", lambda m: {"status": "SUCCESS", "files": [{"filename": "a.py", "content": "eval(1)"}]})
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    res = parallel_scan_entry()
    assert len(res) == 3

def test_parallel_scan_entry_error(monkeypatch):
    monkeypatch.setattr("src.scan.parallel.read_state", lambda m: {"status": "ERROR", "reason": "bad triage"})
    errors = []
    monkeypatch.setattr("src.scan.parallel.write_error", lambda m, r: errors.append(r))
    res = parallel_scan_entry()
    assert len(res) == 0
    assert len(errors) == 1

def test_reach_consensus():
    mock_findings = [
        {"file": "a.py", "line": 1, "confidence": 0.5, "severity": "HIGH"},
        {"file": "a.py", "line": 1, "confidence": 0.9, "severity": "CRITICAL"},
        {"file": "b.py", "line": 5, "confidence": 0.8, "severity": "MEDIUM"}
    ]
    res = reach_consensus(mock_findings)
    assert res["scanned_files"] == 2
    assert res["total_vulns"] == 2
    assert res["top_severity"] == "CRITICAL"

def test_reach_consensus_exception(monkeypatch):
    errors = []
    monkeypatch.setattr("src.scan.consensus.write_error", lambda m, r: errors.append(r))
    res = reach_consensus(None)
    assert res == {}
    assert len(errors) == 1

def test_save_scan_results(monkeypatch, tmp_path):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    res = {"scanned_files": 1, "total_vulns": 1, "top_severity": "CRITICAL"}
    save_scan_results(res)
    d = json.loads((tmp_path / "2_consensus.json").read_text())
    assert d["status"] == "SUCCESS"
    assert d["top_severity"] == "CRITICAL"

def test_save_scan_results_exception(monkeypatch):
    errors = []
    monkeypatch.setattr("src.scan.state_writer.write_error", lambda m, r: errors.append(r))
    def mock_write(*args, **kwargs):
        raise Exception("crash")
    monkeypatch.setattr("src.scan.state_writer.write_state", mock_write)
    save_scan_results({})
    assert len(errors) == 1
