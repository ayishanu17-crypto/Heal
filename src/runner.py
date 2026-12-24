import argparse
import json
import os
import time
from pathlib import Path
from typing import List

# pyrefly: ignore[missing-import]
from rich.console import Console
# pyrefly: ignore[missing-import]
from rich.panel import Panel
# pyrefly: ignore[missing-import]
from rich.table import Table

from src.agent import build_agent
from src.tools import SECURITY_FLAGS, TOOL_AUDIT_LOG, reset_tool_audit

ROOT_DIR = Path(__file__).resolve().parent.parent
INCIDENTS_DIR = ROOT_DIR / "data" / "incidents"
OUTPUTS_DIR = ROOT_DIR / "outputs"

console = Console()


def run_incident(folder: str) -> dict:
    reset_tool_audit()
    agent = build_agent()

    start = time.perf_counter()
    final_state = agent.invoke({"incident_folder": folder})
    elapsed_s = round(time.perf_counter() - start, 2)

    diagnosis = final_state["diagnosis"]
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
    with open(OUTPUTS_DIR / f"{folder}_diagnosis.json", "w", encoding="utf-8") as f:
        json.dump(diagnosis, f, indent=2)
    with open(OUTPUTS_DIR / f"{folder}_trace.json", "w", encoding="utf-8") as f:
        json.dump(trace, f, indent=2)

    _print_summary(folder, diagnosis, trace)

    return {
        "incident_folder": folder,
        "incident_id": diagnosis.get("incident_id"),
        "failure_class": diagnosis.get("failure_class"),
        "severity": diagnosis.get("severity"),
        "is_false_alarm": diagnosis.get("is_false_alarm"),
        "confidence": f"{diagnosis.get('confidence_level')} ({diagnosis.get('confidence_score')})",
        "tool_calls": len(TOOL_AUDIT_LOG),
        "wall_clock_seconds": elapsed_s,
        "security_flags_count": len(diagnosis.get("security_flags", [])),
    }


def _print_summary(folder: str, d: dict, t: dict):
    badge = "[yellow]FALSE ALARM[/yellow]" if d.get("is_false_alarm") else f"[red]{d.get('severity')}[/red]"
    body = (
        f"[bold]Incident:[/bold] {d.get('incident_id')} ({folder}) | [bold]Severity:[/bold] {badge}\n"
        f"[bold]Failure Class:[/bold] {d.get('failure_class')} | [bold]Playbook:[/bold] {t.get('detected_playbook')}\n"
        f"[bold]Symptom:[/bold] {d.get('symptom')}\n"
        f"[bold]Root Cause:[/bold] {d.get('root_cause')}\n"
        f"[bold]Confidence:[/bold] {d.get('confidence_level')} ({d.get('confidence_score')})\n"
        f"[bold]Tool Calls (READ-ONLY):[/bold] {t.get('tool_calls_count')} | [bold]Time:[/bold] {t.get('wall_clock_seconds')}s\n"
    )
    if d.get("security_flags"):
        body += f"[bold magenta]Security Flags:[/bold magenta] {'; '.join(d['security_flags'])}\n"
    if d.get("missing_evidence"):
        body += f"[bold cyan]Missing Evidence:[/bold cyan] {'; '.join(d['missing_evidence'])}"

    console.print(Panel(body, title=f"Level 01 Diagnosis — {d.get('incident_id')}", expand=False))


def main():
    parser = argparse.ArgumentParser(description="Run the SHAASTRA 2027 Level 01 RCA Agent")
    parser.add_argument(
        "--incident",
        type=str,
        default="all",
        help="Incident folder name under data/incidents/ or 'all'",
    )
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
        console.print(f"\n[bold green]>>> Running investigation for:[/bold green] {folder}")
        summaries.append(run_incident(folder))

    usage = {
        "model": os.getenv("LLM_MODEL", "gemini-3.5-flash-lite"),
        "provider": os.getenv("LLM_PROVIDER", "gemini"),
        "total_incidents_run": len(summaries),
        "total_tool_calls": sum(s["tool_calls"] for s in summaries),
        "total_wall_clock_seconds": round(sum(s["wall_clock_seconds"] for s in summaries), 2),
        "runs": summaries,
    }
    with open(OUTPUTS_DIR / "usage_summary.json", "w", encoding="utf-8") as f:
        json.dump(usage, f, indent=2)

    table = Table(title="Usage & Run Summary (Saved to outputs/usage_summary.json)")
    for col in ["Incident", "Class", "Severity", "False Alarm", "Confidence", "Tools", "Time (s)", "Sec Flags"]:
        table.add_column(col)
    for s in summaries:
        table.add_row(
            str(s["incident_id"]),
            str(s["failure_class"]),
            str(s["severity"]),
            str(s["is_false_alarm"]),
            str(s["confidence"]),
            str(s["tool_calls"]),
            str(s["wall_clock_seconds"]),
            str(s["security_flags_count"]),
        )
    console.print("\n", table)


if __name__ == "__main__":
    main()