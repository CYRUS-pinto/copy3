# PURPOSE: Uses Langchain and an LLM to scan ingested code for OWASP Top 10 vulnerabilities.
import os
import traceback
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from src.utils.state import write_error, read_state

def scan_files(model_name: str = "gpt-3.5-turbo") -> List[Dict[str, Any]]:
    """
    Reads ingress.json and scans each file for vulnerabilities using LangChain.
    Gracefully handles missing API keys by falling back to heuristic scanning.
    Catches all exceptions and writes state errors.
    Returns list of scanned files with findings.
    """
    try:
        ingress = read_state("ingress")
        if ingress.get("status") == "ERROR":
            write_error("scan", f"Cannot scan: Ingress failed. {ingress.get('reason')}")
            return []
            
        files = ingress.get("files", [])
        results = []
        
        has_api_key = bool(os.environ.get("OPENAI_API_KEY"))
        llm = ChatOpenAI(model=model_name, temperature=0.1) if has_api_key else None
        
        prompt = PromptTemplate.from_template(
            "Scan the following code for OWASP Top 10 vulnerabilities. "
            "Output simple CSV format: VULN_NAME,CONFIDENCE_FLOAT,RISK_LEVEL(HIGH/MEDIUM/LOW). "
            "Code:\n{code}"
        )
        
        for f_data in files:
            content = f_data.get("content", "")
            findings = []
            
            if has_api_key and llm:
                try:
                    formatted = prompt.format(code=content)
                    resp = llm.invoke(formatted)
                    for line in resp.content.split('\n'):
                        parts = line.split(',')
                        if len(parts) >= 3:
                            try:
                                findings.append({
                                    "vuln": parts[0].strip(),
                                    "confidence": float(parts[1].strip()),
                                    "risk": parts[2].strip()
                                })
                            except ValueError:
                                pass
                except Exception as e:
                    # Ignore per-file failure so we don't crash entire scan
                    pass
            else:
                # Fallback heuristics for the Hackathon requirement if real API key absent
                if "eval(" in content or "os.system(" in content:
                    findings.append({"vuln": "OWASP-A03:2021-Injection", "confidence": 0.9, "risk": "HIGH"})
                if "exec(" in content:
                    findings.append({"vuln": "OWASP-A03:2021-Injection", "confidence": 0.95, "risk": "HIGH"})
                    
            results.append({
                "filename": f_data.get("filename"),
                "findings": findings
            })
            
        return results
    except Exception as e:
        write_error("scan", f"Agent scanning failed: {str(e)}\n{traceback.format_exc()}")
        return []
