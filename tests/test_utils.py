import json
from pathlib import Path
from src.utils.state import write_state, read_state, write_error

def test_write_read_state(monkeypatch, tmp_path):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    
    # Test valid write
    data = {"hello": "world"}
    write_state("test_mod", data)
    assert (tmp_path / "test_mod.json").exists()
    
    # Test valid read
    res = read_state("test_mod")
    assert res == data
    
def test_read_missing_state(monkeypatch, tmp_path):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    res = read_state("missing_mod")
    assert res.get("status") == "ERROR"

def test_write_error_helper(monkeypatch, tmp_path):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    write_error("test_err", "Some reason")
    res = read_state("test_err")
    assert res.get("status") == "ERROR"
    assert res.get("reason") == "Some reason"
    
def test_write_throws_exception(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    
    # Make dir writing fail
    class BadPath:
        def mkdir(self, *args, **kwargs):
            raise Exception("Mocked mkdir crash")
    
    monkeypatch.setattr("src.utils.state.STATE_DIR", BadPath())
    
    write_state("crash_mod", {"a": 1})
    out, err = capsys.readouterr()
    assert "CRITICAL" in out

def test_read_throws_exception(monkeypatch, tmp_path):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    # create invalid json
    file_path = tmp_path / "bad.json"
    file_path.write_text("{bad json")
    
    res = read_state("bad")
    assert res.get("status") == "ERROR"
    assert "Exception reading" in res.get("reason")
