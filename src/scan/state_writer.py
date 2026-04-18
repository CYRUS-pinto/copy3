# PURPOSE: Writes consensus scan results to the state bus safely.
from typing import List, Dict, Any
import traceback
from src.utils.state import write_state, write_error

def save_scan_results(final_findings: Dict[str, Any]) -> None:
    """
    Saves the final scan consensus to .zenith_state/2_consensus.json.
    """
    try:
        payload = final_findings
        payload["status"] = "SUCCESS"
        write_state("2_consensus", payload)
    except Exception as e:
        write_error("2_consensus", f"Failed to save scan state: {str(e)}\n{traceback.format_exc()}")
