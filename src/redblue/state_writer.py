# PURPOSE: Writes the final exploit and patch combinations to the JSON state bus.
from typing import List, Dict, Any
import traceback
from src.utils.state import write_state, write_error

def save_redblue_results(exploits: List[Dict[str, Any]], patches: List[Dict[str, Any]]) -> None:
    """
    Serializes both Red Team and Blue Team actions into redblue.json.
    """
    try:
        payload = {
            "status": "SUCCESS",
            "exploits": exploits,
            "patches": patches,
            "total_red_files": len(exploits),
            "total_blue_files": len(patches)
        }
        write_state("redblue", payload)
    except Exception as e:
        write_error("redblue", f"Failed to save redblue state: {str(e)}\n{traceback.format_exc()}")
