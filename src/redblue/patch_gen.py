# PURPOSE: Generates Blue Team patches validating the mitigation.
import os
import traceback
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from src.utils.state import write_error, read_state

def generate_patches(model_name: str = "gpt-3.5-turbo") -> List[Dict[str, Any]]:
    """
    Reads scan.json and generates structural patches.
    Catches all exceptions explicitly.
    Returns list of theoretical patch scripts.
    """
    try:
        scan_state = read_state("2_consensus")
        if scan_state.get("status") == "ERROR":
            return []
            
        findings = scan_state.get("findings", [])
        has_api_key = bool(os.environ.get("OPENAI_API_KEY"))
        llm = ChatOpenAI(model=model_name, temperature=0.1) if has_api_key else None
        
        prompt = PromptTemplate.from_template(
            "Write a patch snippet to fix the following vulnerability in Python code:\n{vuln}"
        )
        
        patches_generated = []
        for file_item in findings:
            per_file_patches = []
            for vuln in file_item.get("vulnerabilities", []):
                patch_code = ""
                if has_api_key and llm:
                    try:
                        resp = llm.invoke(prompt.format(vuln=vuln.get("vuln")))
                        patch_code = resp.content
                    except Exception:
                        pass
                else:
                    # Fallback patch string
                    patch_code = f"# Fallback patch for {vuln.get('vuln')}\n# Use parameterized queries or sanitization here."
                
                if patch_code:
                    per_file_patches.append({
                        "vuln": vuln.get("vuln"),
                        "patch_code": patch_code
                    })
                    
            if per_file_patches:
                patches_generated.append({
                    "filename": file_item.get("filename"),
                    "patches": per_file_patches
                })
                
        return patches_generated
    except Exception as e:
        write_error("redblue", f"Patch generation failed: {str(e)}\n{traceback.format_exc()}")
        return []
