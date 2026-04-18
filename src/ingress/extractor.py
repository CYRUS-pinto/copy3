# PURPOSE: Extract source files from a zip archive or local directory for scanning.
from pathlib import Path
import zipfile
import traceback
from typing import List, Dict, Any
from src.utils.state import write_error

def extract_source(path: str) -> List[Dict[str, str]]:
    """
    Extracts all Python files from a given zip or directory path.
    Catches all exceptions locally and writes error to state.
    Returns a List of dicts with 'filename' and 'content'.
    """
    try:
        source_path = Path(path)
        files_data = []

        if not source_path.exists():
            write_error("ingress", f"Source path {path} does not exist.")
            return []

        if source_path.is_file() and source_path.suffix == '.zip':
            with zipfile.ZipFile(source_path, 'r') as zf:
                for file_info in zf.infolist():
                    if file_info.filename.endswith('.py'):
                        content = zf.read(file_info.filename).decode('utf-8', errors='replace')
                        files_data.append({"filename": file_info.filename, "content": content})
        elif source_path.is_dir():
            for py_file in source_path.rglob("*.py"):
                with open(py_file, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
                # Store relative paths nicely
                files_data.append({"filename": py_file.as_posix().replace(source_path.as_posix() + '/', ''), "content": content})
        else:
            write_error("ingress", f"Source path {path} is neither a zip nor a directory.")
            return []
            
        return files_data
    except Exception as e:
        write_error("ingress", f"Failed to extract source: {str(e)}\n{traceback.format_exc()}")
        return []
