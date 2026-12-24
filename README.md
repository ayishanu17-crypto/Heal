# SHAASTRA 2027 — Self-Healing Platform (Level 01 Agent)

An autonomous, **strictly read-only** AI Incident Intelligence Agentic Framework built with **LangGraph** and **Gemini** for the SHAASTRA 2027 Self-Healing Platform Hackathon.

Given an abnormal signal from a data platform, the agent autonomously executes:
> **Observe & Detect → Investigate (Read-Only Tool Loop) → Diagnose (Structured 12-Part RCA)**

It separates downstream symptoms from upstream root causes, grounds every claim in retrieved evidence, detects false alarms, masks sensitive credentials, flags indirect prompt-injection attempts, and never modifies any underlying system.

---

## Key Features

* **Strictly Read-Only Boundary (`src/tools.py`):** All investigation tools (`get_alert`, `read_logs`, `read_metrics`, `get_recent_changes`, `get_lineage`, `search_past_incidents`) are strictly read-only with full per-call audit logging. No write, restart, redeploy, or permission-change tools exist.
* **Reusable Playbook Framework (`playbooks/`):** Failure classes are defined in YAML (`schema_contract.yaml`, `auth_permissions.yaml`, `data_pipeline.yaml`) with a `generic_fallback.yaml` for unseen classes. Add a new failure class by dropping in a YAML file—no agent code changes required.
* **Security & Untrusted Data Guardrails (`src/security.py`):**
  * Automatically masks API keys, bearer tokens, passwords, and email addresses before data reaches the LLM or output reports.
  * Detects and flags indirect prompt-injection patterns embedded in logs or tickets and instructs the agent to treat all retrieved text strictly as data.
* **Evidence-Grounded 12-Part Output (`src/schemas.py`):** Emits a validated Pydantic/JSON `DiagnosisReport` containing evidence IDs (`EV-1`, `EV-2`, ...), evaluated hypotheses, timeline, dependency blast radius, symptom vs. root cause, confidence assessment, missing evidence, and security flags.
* **Reproducibility & Usage Tracking (`src/runner.py`):** Uses `temperature=0.0` and exports step-by-step tool audit traces plus a `usage_summary.json` (model, tool-call counts, and wall-clock time).

---

## Architecture

```text
Initial Abnormal Signal
          │
          ▼
   [ observe_detect ]  ──► Selects matching YAML playbook (or generic_fallback)
          │
          ▼
    [ investigate ]  ◄──┐
          │             │  Loops up to 6 turns until
    (tool calls?)       │  evidence is sufficient
          │             │
          ▼             │
  [ READ_ONLY_TOOLS ] ──┘  (Auto-sanitized: secret masking + injection check)
          │
          ▼
      [ diagnose ]  ──► Structured 12-part DiagnosisReport (JSON)
                        + Tool Audit Trace (JSON)
                        + Usage Summary (JSON)