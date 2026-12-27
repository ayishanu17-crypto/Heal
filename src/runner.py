import argparse
import json
import os
import time
from pathlib import Path
from typing import List

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.agent import build_agent
from src.report_html import render_approval_html
from src.tools import SECURITY_FLAGS, TOOL_AUDIT_LOG, reset_tool_audit

ROOT_DIR = Path(__file__).resolve().parent.parent
INCIDENTS_DIR = ROOT_DIR / "data" / "incidents"
OUTPUTS_DIR = ROOT_DIR / "outputs"

console = Console()


def _prompt_human_gate(package: dict) -> dict:
    console.print("\n[bold cyan]=== HUMAN APPROVAL GATE (HARD BOUNDARY) ===[/bold cyan]")
    console.print("1) [green]Approve[/green] proposed recommendation (still NOT auto-executed)")
    console.print("2) [red]Reject[/red] proposed recommendation")
    console.print("3) [yellow]Request more investigation[/yellow]")
    choice = input("Select decision [1/2/3] (Enter to leave PENDING): ").strip()
    notes = input("Reviewer notes (optional): ").strip() or None

    mapping = {
        "1": "APPROVED",
        "2": "REJECTED",
        "3": "MORE_INVESTIGATION_REQUESTED",
    }
    package["status"] = mapping.get(choice, "PENDING_HUMAN_APPROVAL")
    package["human_reviewer_notes"] = notes
    return package


def run_incident(folder: str, interactive_gate: bool = False) -> dict:
    reset_tool_audit()
    agent = build_agent()

    start = time.perf_counter()
    final_state = agent.invoke({"incident_folder": folder})
    elapsed_s = round(time.perf_counter() - start, 2)

    package = final_state["approval_package"]
    diagnosis = package["diagnosis"]
    remediation = package["remediation"]

    if interactive_gate:
        package = _prompt_human_gate(package)

    trace = {
        "incident_folder": folder,
        "detected_playbook": final_state.get("detected_class"),
        "investigation_turns": final_state.get("investigation_turns", 0),
        "wall_clock_seconds": elapsed_s,
        "tool_calls_count": len(TOOL_AUDIT_LOG),
        "security_flags": list(SECURITY_FLAGS),
        "tool_audit_log": list(TOOL_AUDIT_LOG),
    }

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUTS_DIR / f"{folder}_approval_package.json", "w", encoding="utf-8") as f:
        json.dump(package, f, indent=2)
    render_approval_html(package, OUTPUTS_DIR / f"{folder}_approval_package.html")
    with open(OUTPUTS_DIR / f"{folder}_trace.json", "w", encoding="utf-8") as f:
        json.dump(trace, f, indent=2)

    _print_summary(folder, package, trace)

    return {
        "incident_folder": folder,
        "incident_id": diagnosis.get("incident_id"),
        "failure_class": diagnosis.get("failure_class"),
        "severity": diagnosis.get("severity"),
        "is_false_alarm": diagnosis.get("is_false_alarm"),
        "confidence": f"{diagnosis.get('confidence_level')} ({diagnosis.get('confidence_score')})",
        "gate_status": package.get("status"),
        "tool_calls": len(TOOL_AUDIT_LOG),
        "wall_clock_seconds": elapsed_s,
        "security_flags_count": len(diagnosis.get("security_flags", [])),
    }


def _print_summary(folder: str, pkg: dict, t: dict):
    d = pkg["diagnosis"]
    r = pkg["remediation"]
    badge = "[yellow]FALSE ALARM[/yellow]" if d.get("is_false_alarm") else f"[red]{d.get('severity')}[/red]"
    body = (
        f"[bold]Package:[/bold] {pkg.get('package_id')} | [bold]Gate Status:[/bold] {pkg.get('status')}\n"
        f"[bold]Severity:[/bold] {badge} | [bold]Class:[/bold] {d.get('failure_class')} | [bold]Confidence:[/bold] {d.get('confidence_level')} ({d.get('confidence_score')})\n"
        f"[bold]Symptom:[/bold] {d.get('symptom')}\n"
        f"[bold]Root Cause:[/bold] {d.get('root_cause')}\n"
        f"[bold]Recommended Fix (NOT APPLIED):[/bold] {r.get('action_title')}\n"
        f"[bold]Tool Calls (READ-ONLY):[/bold] {t.get('tool_calls_count')} | [bold]Time:[/bold] {t.get('wall_clock_seconds')}s\n"
    )
    if d.get("security_flags"):
        body += f"[bold magenta]Security Flags:[/bold magenta] {'; '.join(d['security_flags'])}\n"
    console.print(Panel(body, title=f"Level 02 Approval Package — {d.get('incident_id')}", expand=False))


def main():
    parser = argparse.ArgumentParser(description="Run the SHAASTRA 2027 Level 02 Self-Healing Advisor")
    parser.add_argument("--incident", type=str, default="all", help="Incident folder name or 'all'")
    parser.add_argument("--interactive-gate", action="store_true", help="Prompt for human Approve/Reject/More-Info decision")
    args = parser.parse_args()

    if args.incident == "all":
        folders: List[str] = sorted(p.name for p in INCIDENTS_DIR.iterdir() if p.is_dir())
    else:
        folders = [args.incident]

    if not folders:
        console.print("[red]No incident folders found in data/incidents/[/red]")
        return

    summaries = []
    for folder in folders:
        console.print(f"\n[bold green]>>> Running Level 02 workflow for:[/bold green] {folder}")
        summaries.append(run_incident(folder, interactive_gate=args.interactive_gate))

    usage = {
        "model": os.getenv("LLM_MODEL", "gemini-2.5-flash"),
        "provider": os.getenv("LLM_PROVIDER", "gemini"),
        "total_incidents_run": len(summaries),
        "total_tool_calls": sum(s["tool_calls"] for s in summaries),
        "total_wall_clock_seconds": round(sum(s["wall_clock_seconds"] for s in summaries), 2),
        "runs": summaries,
    }
    with open(OUTPUTS_DIR / "usage_summary.json", "w", encoding="utf-8") as f:
        json.dump(usage, f, indent=2)

    table = Table(title="Level 02 Usage & Run Summary (outputs/usage_summary.json)")
    for col in ["Incident", "Class", "Severity", "False Alarm", "Confidence", "Gate", "Tools", "Time (s)", "Sec Flags"]:
        table.add_column(col)
    for s in summaries:
        table.add_row(
            str(s["incident_id"]),
            str(s["failure_class"]),
            str(s["severity"]),
            str(s["is_false_alarm"]),
            str(s["confidence"]),
            str(s["gate_status"]),
            str(s["tool_calls"]),
            str(s["wall_clock_seconds"]),
            str(s["security_flags_count"]),
        )
    console.print("\n", table)


if __name__ == "__main__":
    main()