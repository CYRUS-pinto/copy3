import pytest
from pathlib import Path
import zipfile
import json
from src.ingress.extractor import extract_source
from src.ingress.state_writer import ingest_to_state

def test_extract_source_dir(tmp_path, monkeypatch):
    monkeypatch.setattr("src.ingress.extractor.write_error", lambda m, r: None)
    
    d = tmp_path / "src_test"
    d.mkdir()
    p = d / "hello.py"
    p.write_text("print('hello')", encoding='utf-8')
    
    p2 = d / "data.txt"
    p2.write_text("ignore me")
    
    res = extract_source(str(d))
    assert len(res) == 1
    assert res[0]["filename"] == "hello.py"
    assert res[0]["content"] == "print('hello')"

def test_extract_source_zip(tmp_path, monkeypatch):
    monkeypatch.setattr("src.ingress.extractor.write_error", lambda m, r: None)
    
    zip_path = tmp_path / "test.zip"
    with zipfile.ZipFile(zip_path, 'w') as zf:
        zf.writestr("test.py", "print('zip')")
        zf.writestr("data.txt", "ignore")
        
    res = extract_source(str(zip_path))
    assert len(res) == 1
    assert res[0]["filename"] == "test.py"
    assert res[0]["content"] == "print('zip')"

def test_extract_source_missing(tmp_path, monkeypatch):
    errors = []
    monkeypatch.setattr("src.ingress.extractor.write_error", lambda m, r: errors.append(r))
    
    res = extract_source(str(tmp_path / "nonexistent"))
    assert res == []
    assert len(errors) == 1

def test_extract_source_wrong_filetype(tmp_path, monkeypatch):
    errors = []
    monkeypatch.setattr("src.ingress.extractor.write_error", lambda m, r: errors.append(r))
    bad_file = tmp_path / "foo.bar"
    bad_file.write_text("hi")
    
    res = extract_source(str(bad_file))
    assert res == []
    assert len(errors) == 1

def test_extract_exception(monkeypatch):
    res = extract_source(None)
    assert res == []

def test_ingest_state(monkeypatch, tmp_path):
    monkeypatch.setattr("src.utils.state.STATE_DIR", tmp_path)
    
    data = [{"filename": "a.py", "content": "1"}]
    ingest_to_state(data)
    
    out_file = tmp_path / "1_triage.json"
    assert out_file.exists()
    out = json.loads(out_file.read_text())
    assert out["status"] == "SUCCESS"
    assert out["total_files"] == 1

def test_ingest_empty(monkeypatch, tmp_path):
    errors = []
    monkeypatch.setattr("src.ingress.state_writer.write_error", lambda m, r: errors.append(r))
    
    ingest_to_state([])
    assert len(errors) == 1

def test_ingest_exception(monkeypatch, tmp_path):
    errors = []
    monkeypatch.setattr("src.ingress.state_writer.write_error", lambda m, r: errors.append(r))
    
    def mock_write(*args, **kwargs):
        raise Exception("Crash")
    monkeypatch.setattr("src.ingress.state_writer.write_state", mock_write)
    
    ingest_to_state([{"filename": "a.py", "content": "1"}])
    assert len(errors) == 1
