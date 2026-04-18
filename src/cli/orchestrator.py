# PURPOSE: Orchestrates the 3 blocks sequentially and visually using rich.
import sys
import argparse
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from src.ingress.extractor import extract_source
from src.ingress.state_writer import ingest_to_state
from src.scan.parallel import parallel_scan_entry
from src.scan.consensus import reach_consensus
from src.scan.state_writer import save_scan_results
from src.redblue.red_team import generate_exploit
from src.redblue.blue_team import generate_patch
from src.redblue.hitl_trigger import launch_hitl

console = Console()

def main():
    parser = argparse.ArgumentParser(description="Zenith AI-written Code Scanner")
    parser.add_argument("--target", required=True, help="Path to zip or directory to scan.")
    args = parser.parse_args()

    console.rule("[bold blue]Zenith Architect 3-Block Pipeline (Module 3 Enhanced)[/bold blue]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=False,
    ) as progress:
        # Block 1
        t1 = progress.add_task("[cyan]Ingress Block: Extracting Source...", total=None)
        files_data = extract_source(args.target)
        ingest_to_state(files_data)
        progress.update(t1, completed=1, description=f"[green]Ingress Complete: Extracted {len(files_data)} files into 1_triage.json.")

        if not files_data:
            console.print("[red]No files extracted. Exiting.[/red]")
            return

        # Block 2 (Module 2 Parallel)
        t2 = progress.add_task("[yellow]Scan & Consensus Block: Parallel LLM Vulnerability Scanning...", total=None)
        scanned_files = parallel_scan_entry()
        consensus = reach_consensus(scanned_files)
        save_scan_results(consensus)
        
        vuln_count = consensus.get("total_vulns", 0)
        top_sev = consensus.get("top_severity", "PASS")
        
        if top_sev == "CRITICAL":
            sev_render = "[bold red]CRITICAL[/bold red]"
        elif top_sev == "PASS":
            sev_render = "[bold green]PASS[/bold green]"
        else:
            sev_render = f"[bold yellow]{top_sev}[/bold yellow]"
            
        progress.update(t2, completed=1, description=f"[bold]Scan Complete: Identified {vuln_count} vulnerable endpoints. Max Severity: {sev_render}[/bold]")

        if top_sev == "PASS" or not vuln_count or top_sev not in ["CRITICAL", "HIGH"]:
            console.print("[green]No CRITICAL or HIGH vulnerabilities detected. Pipeline terminated successfully.[/green]")
            return

        # Module 3 (Red Team / Blue Team)
        t3 = progress.add_task("[red]Module 3: Generating Red Team Exploit...", total=None)
        generate_exploit()
        progress.update(t3, completed=1, description=f"[green]Red Team Proof-of-Concept created at 3_exploit.py.[/green]")
        
        t4 = progress.add_task("[blue]Module 3: Synthesizing Blue Team Patch...", total=None)
        generate_patch()
        progress.update(t4, completed=1, description=f"[green]Blue Team Secure Patch generated at 3_patch.py.[/green]")

        t5 = progress.add_task("[magenta]Triggering HITL Dashboard...", total=None)
        launch_hitl()
        progress.update(t5, completed=1, description=f"[green]HITL payload staged at 4_hitl_payload.json.[/green]")

    console.rule("[bold green]Wait For Dashboard Approval[/bold green]")
    console.print("\n[bold green]Patch ready. Opening review dashboard...[/bold green]")
    console.print("Waiting for ACCEPT / REJECT signal via React UI...")

    import time
    from src.utils.state import read_state
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=False,
    ) as progress:
        t6 = progress.add_task("[yellow]Awaiting Human-In-The-Loop Review...[/yellow]", total=None)
        decision_data = {}
        while True:
            state = read_state("5_decision")
            if state.get("status") == "SUCCESS":
                decision_data = state
                break
            time.sleep(1)
            
        progress.update(t6, completed=1, description="[bold green]HITL Review Received.[/bold green]")

    decision = decision_data.get('decision', 'UNKNOWN')
    decision_color = "green" if decision == "ACCEPT" else "red"
    console.rule(f"[bold {decision_color}]Pipeline Execution Concluded: {decision}[/bold {decision_color}]")
    
    # Read hitl payload to get final trust score
    hitl_payload = read_state("4_hitl_payload")
    trust_score = hitl_payload.get("trust_score", 0.0) if hitl_payload else 0.0
    console.print(f"\n[bold green]Final Trust Score: {trust_score}[/bold green]")

if __name__ == "__main__":
    main()
