from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.runner import OUTPUTS_DIR, run_incident

app = FastAPI(title="Self-Healing Platform — Level 02 Advisor API")


class AlertWebhookPayload(BaseModel):
    incident_folder: str
    source: Optional[str] = "monitoring_webhook"


@app.get("/health")
def health():
    return {"status": "ok", "mode": "READ_ONLY_ADVISOR"}


@app.post("/webhook/alert")
def receive_alert(payload: AlertWebhookPayload, background_tasks: BackgroundTasks):
    """Automatically triggers the Level 02 investigation when an alert fires."""
    background_tasks.add_task(run_incident, payload.incident_folder, False)
    return {
        "accepted": True,
        "incident_folder": payload.incident_folder,
        "message": "Investigation started autonomously in background. Report will stop at human approval gate.",
        "report_url": f"/reports/{payload.incident_folder}",
    }


@app.get("/reports/{incident_folder}")
def get_html_report(incident_folder: str):
    """Serve the human-readable HTML Approval Package."""
    report_path: Path = OUTPUTS_DIR / f"{incident_folder}_approval_package.html"
    if not report_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Report not ready yet. Please retry in ~30 seconds.",
        )
    return FileResponse(report_path, media_type="text/html")

from src.live_tools import (
    check_live_endpoint,
    get_github_recent_commits,
    get_vercel_env_keys,
)


class LiveInspectPayload(BaseModel):
    url: str
    github_repo: str
    vercel_project_id: Optional[str] = None


@app.post("/webhook/live")
def inspect_live_project(payload: LiveInspectPayload):
    """Generic endpoint: any project can call this to run a read-only live inspection."""
    results = {
        "endpoint_check": check_live_endpoint.invoke({"url": payload.url}),
        "recent_commits": get_github_recent_commits.invoke({"repo": payload.github_repo}),
        "vercel_env_keys": (
            get_vercel_env_keys.invoke({"project_id": payload.vercel_project_id})
            if payload.vercel_project_id
            else "Skipped (no vercel_project_id provided)."
        ),
        "mode": "READ_ONLY_ADVISOR — No changes applied.",
    }
    return results