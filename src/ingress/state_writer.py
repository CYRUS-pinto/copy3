# PURPOSE: Take raw extracted code files and write them to the ingress state safely.
from typing import List, Dict, Any
import traceback
from src.utils.state import write_state, write_error

def ingest_to_state(files_data: List[Dict[str, str]]) -> None:
    """
    Accepts extracted files and structures them into the triage payload.
    Writes to .zenith_state/1_triage.json and catches all exceptions.
    """
    try:
        if not files_data:
            write_error("1_triage", "No valid python files extracted to ingest.")
            return
            
        payload = {
            "status": "SUCCESS",
            "files": files_data,
            "total_files": len(files_data)
        }
        write_state("1_triage", payload)
    except Exception as e:
        write_error("1_triage", f"Failed to serialize triage state: {str(e)}\n{traceback.format_exc()}")
