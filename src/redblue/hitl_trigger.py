# PURPOSE: Aggregates Red/Blue artifacts into 4_hitl_payload.json and triggers browser.
import os
import webbrowser
import traceback
from src.utils.state import read_state, write_state, write_error

def launch_hitl() -> None:
    """
    Reads 2_consensus.json, 3_exploit.py, 3_patch.py.
    Writes .zenith_state/4_hitl_payload.json.
    Opens http://localhost:5173.
    """
    try:
        consensus = read_state("2_consensus")
        if consensus.get("status") == "ERROR" or not consensus.get("findings"):
            return
            
        top_sev = consensus.get("top_severity", "PASS")
        if top_sev not in ["CRITICAL", "HIGH"]:
            return
            
        top_finding = consensus["findings"][0]
        finding_summary = top_finding.get("vuln_type", "Vulnerability")
        original_code = top_finding.get("snippet", "")
        confidence = top_finding.get("confidence", 0.0)
        trust_score = round(confidence * 100, 2)
        
        exploit_code = ""
        exploit_path = os.path.join(".zenith_state", "3_exploit.py")
        if os.path.exists(exploit_path):
            with open(exploit_path, "r", encoding="utf-8") as f:
                exploit_code = f.read()
                
        patched_code = ""
        patch_path = os.path.join(".zenith_state", "3_patch.py")
        if os.path.exists(patch_path):
            with open(patch_path, "r", encoding="utf-8") as f:
                patched_code = f.read()
                
        payload = {
            "status": "SUCCESS",
            "original_code": original_code,
            "patched_code": patched_code,
            "exploit_code": exploit_code,
            "finding_summary": finding_summary,
            "trust_score": trust_score
        }
        
        write_state("4_hitl_payload", payload)
        
        try:
            webbrowser.open("http://localhost:5173")
        except Exception:
            pass # Ignore if no browser head natively on server
        
    except Exception as e:
        write_error("hitl", f"Failed to trigger HITL: {str(e)}\n{traceback.format_exc()}")
