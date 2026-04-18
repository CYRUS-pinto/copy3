# PURPOSE: Modular scanner taking an LLM client to find OWASP Top 10 vulnerabilities.
import json
from typing import Dict, Any, List
from langchain_core.prompts import PromptTemplate

async def scan_file(client_name: str, llm_client, file_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Takes file data and scans it using the provided LLM client.
    Returns: [{file, line, vuln_type, severity, snippet, confidence}]
    Focuses on OWASP Top 10: SQL injection, hardcoded secrets, insecure auth, missing input validation.
    Catches all exceptions for 3-strike fault isolation.
    """
    try:
        content = file_data.get("content", "")
        filename = file_data.get("filename", "")
        
        prompt = PromptTemplate.from_template(
            "Act as an OWASP Top 10 Security Scanner.\n"
            "Scan this code for SQL injection, hardcoded secrets, insecure auth, missing input validation.\n"
            "Output JSON format strictly: list of dicts with keys: line (int), vuln_type (str), severity (CRITICAL/HIGH/MEDIUM/LOW), snippet (str), confidence (float between 0.0 and 1.0).\n"
            "Code:\n{code}"
        )
        
        findings = []
        if llm_client:
            try:
                resp = await llm_client.ainvoke(prompt.format(code=content))
                text = resp.content
                if "```json" in text:
                    text = text.split("```json")[1].split("```")[0]
                elif "```" in text:
                    text = text.split("```")[1].split("```")[0]
                parsed = json.loads(text.strip())
                for p in parsed:
                    findings.append({
                        "file": filename,
                        "line": int(p.get("line", 0)),
                        "vuln_type": p.get("vuln_type", "Unknown"),
                        "severity": p.get("severity", "MEDIUM").upper(),
                        "snippet": p.get("snippet", ""),
                        "confidence": float(p.get("confidence", 0.5)),
                        "agent": client_name
                    })
            except Exception:
                pass
        else:
            if "eval(" in content:
                findings.append({
                    "file": filename,
                    "line": content.count('\n', 0, content.find("eval(")) + 1,
                    "vuln_type": "OS Command Injection",
                    "severity": "CRITICAL",
                    "snippet": "eval(",
                    "confidence": 0.9,
                    "agent": client_name
                })
        return findings
    except Exception:
        return []
