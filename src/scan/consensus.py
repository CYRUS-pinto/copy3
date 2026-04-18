# PURPOSE: Deduplicates and picks highest confidence findings by (file, line).
from typing import Dict, Any, List
import traceback
from src.utils.state import write_error

def reach_consensus(flat_findings: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Reads 3 agent findings lists (merged flat).
    Groups by (file, line). Picks highest confidence finding per group.
    Returns {findings:[...], scanned_files:N, total_vulns:N, top_severity:CRITICAL|HIGH|MEDIUM}
    Catches all exceptions internally.
    """
    try:
        grouped = {}
        scanned_files_set = set()
        
        for f in flat_findings:
            if not isinstance(f, dict):
                continue
            file_path = f.get("file", "unknown")
            line = f.get("line", 0)
            scanned_files_set.add(file_path)
            
            key = (file_path, line)
            if key not in grouped:
                grouped[key] = f
            else:
                if f.get("confidence", 0) > grouped[key].get("confidence", 0):
                    grouped[key] = f
                    
        final_findings = list(grouped.values())
        
        severity_order = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0}
        top_sev_val = -1
        top_sev_str = "PASS"
        
        for item in final_findings:
            sev = item.get("severity", "LOW")
            if severity_order.get(sev, 0) > top_sev_val:
                top_sev_val = severity_order.get(sev, 0)
                top_sev_str = sev
                
        return {
            "findings": final_findings,
            "scanned_files": len(scanned_files_set),
            "total_vulns": len(final_findings),
            "top_severity": top_sev_str if top_sev_val >= 0 else "PASS"
        }
    except Exception as e:
        write_error("2_consensus", f"Consensus failed: {str(e)}\n{traceback.format_exc()}")
        return {}
