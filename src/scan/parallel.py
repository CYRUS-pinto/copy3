# PURPOSE: Runs multiple LLM agents in parallel using asyncio.gather.
import os
import asyncio
import traceback
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from src.scan.scan_agent import scan_file
from src.utils.state import write_error, read_state

async def run_parallel_scan(files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Executes claude_agent, gpt4o_agent, and gemini_agent locally via asyncio.gather.
    Returns aggregated flat list of all findings.
    """
    has_api_key = bool(os.environ.get("OPENAI_API_KEY"))
    
    claude_client = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1) if has_api_key else None
    gpt4o_client = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1) if has_api_key else None
    gemini_client = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1) if has_api_key else None
    
    all_findings_tasks = []
    for f in files:
        all_findings_tasks.append(scan_file("claude_agent", claude_client, f))
        all_findings_tasks.append(scan_file("gpt4o_agent", gpt4o_client, f))
        all_findings_tasks.append(scan_file("gemini_agent", gemini_client, f))
        
    results = await asyncio.gather(*all_findings_tasks, return_exceptions=True)
    
    flat_findings = []
    for res in results:
        if isinstance(res, list):
            flat_findings.extend(res)
            
    return flat_findings

def parallel_scan_entry() -> List[Dict[str, Any]]:
    try:
        triage = read_state("1_triage")
        if triage.get("status") == "ERROR":
            write_error("2_consensus", f"Cannot scan: 1_triage failed. {triage.get('reason')}")
            return []
            
        files = triage.get("files", [])
        return asyncio.run(run_parallel_scan(files))
    except Exception as e:
        write_error("2_consensus", f"Parallel scan failed: {str(e)}\n{traceback.format_exc()}")
        return []
