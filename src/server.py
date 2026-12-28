import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel

from src.live_tools import (
    check_live_endpoint,
    get_github_recent_commits,
    get_vercel_env_keys,
)
from src.runner import OUTPUTS_DIR, run_incident

app = FastAPI(title="Self-Healing Platform — Level 02 Advisor API")

INCIDENTS_DIR = Path("data/incidents")


class AlertWebhookPayload(BaseModel):
    incident_folder: str
    source: Optional[str] = "monitoring_webhook"


class LiveInspectPayload(BaseModel):
    url: str
    github_repo: str
    vercel_project_id: Optional[str] = None
    summary: Optional[str] = "Live production issue reported via /webhook/live."


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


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


@app.post("/webhook/live")
def inspect_live_project(payload: LiveInspectPayload, background_tasks: BackgroundTasks):
    """Generic endpoint: pulls live read-only data and runs the full Level 02 agent."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", payload.github_repo).strip("_").lower()
    incident_folder = f"live_{slug}"
    incident_dir = INCIDENTS_DIR / incident_folder
    incident_dir.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc).isoformat()
    endpoint_info = check_live_endpoint.invoke({"url": payload.url})
    commits_info = get_github_recent_commits.invoke({"repo": payload.github_repo})
    vercel_info = (
        get_vercel_env_keys.invoke({"project_id": payload.vercel_project_id})
        if payload.vercel_project_id
        else "Skipped (no vercel_project_id provided)."
    )

    (incident_dir / "alert.json").write_text(
        json.dumps(
            {
                "incident_id": f"LIVE-{slug.upper()}",
                "timestamp": now,
                "source": "live_webhook",
                "component": payload.github_repo,
                "summary": payload.summary,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (incident_dir / "logs.json").write_text(
        json.dumps(
            [
                {"ts": now, "component": payload.url, "level": "INFO", "msg": endpoint_info},
                {"ts": now, "component": "vercel_env", "level": "INFO", "msg": vercel_info},
            ],
            indent=2,
        ),
        encoding="utf-8",
    )
    (incident_dir / "changes.json").write_text(
        json.dumps(
            [
                {
                    "commit": "live-github-head",
                    "ts": now,
                    "repo": payload.github_repo,
                    "author": "github",
                    "message": "Recent commits fetched via read-only GitHub API",
                    "diff": commits_info,
                }
            ],
            indent=2,
        ),
        encoding="utf-8",
    )
    (incident_dir / "metrics.json").write_text(
        json.dumps(
            {
                payload.github_repo: {
                    "target_url": payload.url,
                    "vercel_project_id": payload.vercel_project_id or "none",
                }
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    background_tasks.add_task(run_incident, incident_folder, False)

    return {
        "accepted": True,
        "incident_folder": incident_folder,
        "message": "Live data collected. Level 02 investigation running in background (stops at human approval gate).",
        "report_url": f"/reports/{incident_folder}",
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