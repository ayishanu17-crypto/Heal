from pathlib import Path
from typing import Dict, Any
import yaml

PLAYBOOKS_DIR = Path(__file__).resolve().parent.parent / "playbooks"


def load_all_playbooks() -> Dict[str, Dict[str, Any]]:
    playbooks: Dict[str, Dict[str, Any]] = {}
    if not PLAYBOOKS_DIR.exists():
        return playbooks
    for path in sorted(PLAYBOOKS_DIR.glob("*.yaml")):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            if isinstance(data, dict) and "failure_class" in data:
                playbooks[data["failure_class"]] = data
    return playbooks


def get_playbook(failure_class: str) -> Dict[str, Any]:
    playbooks = load_all_playbooks()
    return playbooks.get(failure_class) or playbooks.get("generic_fallback", {
        "failure_class": "generic_fallback",
        "description": "Default investigation strategy.",
        "initial_hypotheses": ["Check logs, metrics, lineage, and recent changes."],
        "evidence_to_check": ["read_logs", "read_metrics", "get_recent_changes", "get_lineage"],
        "confidence_notes": "Be honest about uncertainty if evidence is insufficient.",
    })