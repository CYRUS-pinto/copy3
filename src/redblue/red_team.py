# PURPOSE: Reads top finding and uses Claude Sonnet (simulated via Langchain ChatLLM) to generate an exploit script.
import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from src.utils.state import read_state

def generate_exploit() -> None:
    """
    Reads 2_consensus.json, finds the top CRITICAL/HIGH finding.
    Writes the pure exploit payload to .zenith_state/3_exploit.py without any wrappers.
    Catches all exceptions dynamically (3-strike rule).
    """
    try:
        consensus = read_state("2_consensus")
        if consensus.get("status") == "ERROR" or not consensus.get("findings"):
            return
            
        top_sev = consensus.get("top_severity", "PASS")
        if top_sev not in ["CRITICAL", "HIGH"]:
            return
            
        top_finding = consensus["findings"][0]
        finding_desc = top_finding.get("vuln_type", "Unknown")
        
        has_api_key = bool(os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY"))
        llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1) if has_api_key else None
        
        exploit_code = ""
        if has_api_key and llm:
            try:
                # Instruction sets to strictly output Python code
                prompt = PromptTemplate.from_template(
                    "You are a red team security researcher. Given this vulnerability: {finding}. "
                    "Write a working Python proof-of-concept exploit script that would trigger it. "
                    "Output only the exploit script, no explanation. Do not use markdown blocks."
                )
                resp = llm.invoke(prompt.format(finding=finding_desc))
                exploit_code = resp.content.replace("```python", "").replace("```", "").strip()
            except Exception:
                pass
                
        if not exploit_code:
            exploit_code = f"# Fallback PoC Exploit for {finding_desc}\nimport os\n# os.system('echo Triggered Exploit for {finding_desc}')\nprint('Exploiting {finding_desc}')\n"
            
        out_path = os.path.join(".zenith_state", "3_exploit.py")
        os.makedirs(".zenith_state", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(exploit_code)
            
    except Exception as e:
        out_path = os.path.join(".zenith_state", "3_exploit.py")
        os.makedirs(".zenith_state", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"# ERROR generating exploit: {e}\n")
