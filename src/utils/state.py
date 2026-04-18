# PURPOSE: Manage safe read/write operations to the .zenith_state JSON bus.
import json
import traceback
from pathlib import Path
from typing import Any, Dict

STATE_DIR = Path(".zenith_state")

def write_state(module_name: str, data: Dict[str, Any]) -> None:
    """
    Writes a dictionary to the state bus as a JSON file.
    Catches exceptions and logs to stdout if write fails, ensuring no exceptions are raised.
    """
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        file_path = STATE_DIR / f"{module_name}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"CRITICAL: Could not write state for {module_name}: {e}\n{traceback.format_exc()}")

def read_state(module_name: str) -> Dict[str, Any]:
    """
    Reads a dictionary from the state bus JSON file.
    Catches exceptions and returns an error state dict if reading fails.
    """
    try:
        file_path = STATE_DIR / f"{module_name}.json"
        if not file_path.exists():
            return {"status": "ERROR", "reason": f"State file {module_name}.json not found."}
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"status": "ERROR", "reason": f"Exception reading {module_name}.json: {str(e)}"}

def write_error(module_name: str, reason: str) -> None:
    """
    Helper function to explicitly write an error status to the state bus.
    """
    write_state(module_name, {"status": "ERROR", "reason": reason})
