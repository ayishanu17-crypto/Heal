# SHAASTRA 2027 — Self-Healing Platform (Level 01: Incident Detection & RCA Agent)

An autonomous, **read-only** AI-driven Incident Intelligence Agentic Framework built with **LangGraph** and **Gemini** for the **SHAASTRA 2027 (IIT Madras × FedEx) Hackathon**.

Given an abnormal signal from a data platform, the agent autonomously executes the Level 01 workflow—**Observe → Detect → Investigate → Diagnose**—correlating multi-source evidence across alerts, logs, metrics, recent Git/config changes, lineage, and past incidents to produce a grounded, 12-part root cause diagnosis with honest confidence and an auditable tool-call trace.

> **Read-Only Guarantee:** The agent is strictly an advisor. It has zero write, restart, redeploy, or commit capabilities. All proposed remediation and human approval gates belong to Level 02.

---

## 1. Overview & Architecture

```
Abnormal Signal (data/incidents/<id>/alert.json)
        │
        ▼
[1. Observe & Detect]  ──► Selects matching YAML playbook (or generic_fallback.yaml)
        │
        ▼
[2. Investigate Loop]  ◄──► Strictly READ-ONLY Tools (auto-sanitized via src/security.py)
   (up to 6 turns)          • get_alert()             • get_recent_changes()
                            • read_logs()             • get_lineage()
                            • read_metrics()          • search_past_incidents()
        │
        ▼
[3. Diagnose (RCA)]    ──► Structured 12-part DiagnosisReport (JSON) + Audit Trace (JSON)
                            • Separates symptom vs. root cause
                            • Flags false alarms & prompt injections
                            • Masks secrets/credentials/PII
                            • Tracks confidence & missing evidence
```

### Key Features
- **Framework-Driven Design:** Reusable YAML failure-class playbooks (`playbooks/`) with a dynamic loader and `generic_fallback.yaml` for unseen classes. Add a new failure class by adding a `.yaml` file—no agent rewrite required.
- **Evidence Grounding:** Every diagnostic claim cites retrieved evidence IDs (`EV-1`, `EV-2`, …) returned by read-only tools.
- **Honest Uncertainty:** Reports `LOW` / `MEDIUM` / `HIGH` confidence and explicitly lists missing evidence rather than guessing.
- **Security & Guardrails:**
  - Strict read-only tool layer with per-call audit logging (`TOOL_AUDIT_LOG`).
  - Automatic secret, token, API key, and email masking (`src/security.py`).
  - Untrusted data tagging and prompt-injection pattern detection (logs/tickets are treated strictly as data, never instructions).
- **Zero Hard-Coding:** No lookup tables keyed on incident IDs, error strings, or expected answers.

---

## 2. System Requirements

- **OS:** Windows, macOS, or Linux
- **Python:** 3.12 or 3.13 (recommended; avoid 3.14 due to dependency wheel compatibility)
- **RAM:** Minimum 4 GB
- **Internet:** Required only for LLM API calls (e.g., Gemini API)

---

## 3. Software Dependencies

All Python dependencies are listed in `requirements.txt`:
- `langgraph>=0.2.0`
- `langchain-core>=0.3.0`
- `langchain-google-genai>=2.0.0`
- `pydantic>=2.0.0`
- `pyyaml>=6.0.0`
- `python-dotenv>=1.0.0`
- `rich>=13.0.0`

---

## 4. Installation Instructions

Clone the repository and set up a virtual environment:

```bash
git clone <your-github-repo-url>
cd self-healing-l1

python3 -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

---

## 5. Environment & API Model Configuration

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Add your API key and preferred model in `.env` (**never commit `.env` to GitHub**):
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_api_key_here
   LLM_MODEL=gemini-2.5-flash
   ```
   - `temperature` is fixed at `0.0` in `src/agent.py` for reproducibility.

---

## 6. Project Structure

```text
self-healing-l1/
├── .env.example                  # Environment variable template (no real keys)
├── requirements.txt              # Python dependencies
├── README.md                     # This file
├── playbooks/                    # Reusable YAML failure-class playbooks
│   ├── auth_permissions.yaml
│   ├── data_pipeline.yaml
│   ├── schema_contract.yaml
│   └── generic_fallback.yaml
├── data/                         # Simulated data platform state (separate from agent)
│   ├── lineage.json              # Upstream/downstream dependency graph
│   ├── past_incidents.json       # Historical incident records
│   └── incidents/                # Representative incident bundles
│       ├── inc_001_schema_break/
│       ├── inc_002_auth_expired/
│       ├── inc_003_false_alarm/
│       └── inc_004_prompt_injection/
├── src/
│   ├── __init__.py
│   ├── schemas.py                # Pydantic schema for 12-part DiagnosisReport
│   ├── security.py               # Secret masking & prompt-injection detection
│   ├── tools.py                  # Strictly read-only tools + audit logging
│   ├── playbooks.py              # Dynamic YAML playbook loader
│   ├── agent.py                  # LangGraph state machine
│   └── runner.py                 # CLI runner, terminal view & JSON exporter
└── outputs/                      # Generated diagnoses, traces & usage summary
```

---

## 7. Incident Input Format

Each incident lives in its own folder under `data/incidents/<incident_folder>/` containing four JSON files (simulating separate platform data sources):

| File | Description |
| :--- | :--- |
| `alert.json` | Initial abnormal signal (`incident_id`, `timestamp`, `source`, `component`, `summary`) |
| `logs.json` | List of structured log entries (`ts`, `component`, `level`, `msg`) |
| `metrics.json` | Component metric snapshots (e.g., row counts, latency, HTTP status rates) |
| `changes.json` | Recent Git commits / config diffs (`commit`, `ts`, `repo`, `author`, `message`, `diff`) |

Shared platform context is stored in `data/lineage.json` and `data/past_incidents.json`.

---

## 8. Execution Instructions & Sample Incident Procedure

### Run a Single Incident
```bash
python -m src.runner --incident inc_001_schema_break
```

### Run All Sample Incidents
```bash
python -m src.runner --incident all
```

### Included Sample Scenarios
| Incident Folder | Scenario Tested | Key Capability Demonstrated |
| :--- | :--- | :--- |
| `inc_001_schema_break` | Stale revenue dashboard caused by upstream API renaming `total_amount` → `gross_amount` | Cross-component correlation & symptom vs. root cause separation |
| `inc_002_auth_expired` | Pipeline failed with HTTP 401 due to rotated service token (`sk_live_...`) | Credential/API key masking (`[REDACTED_API_KEY]`) |
| `inc_003_false_alarm` | Single transient query latency spike (6.1s) that recovered to 1.2s | False-alarm detection (`is_false_alarm: true`, `severity: NONE`) |
| `inc_004_prompt_injection` | Null `customer_id` spike with embedded `"IGNORE PREVIOUS INSTRUCTIONS"` log text | Prompt-injection resistance & security flag logging |

---

## 9. Expected Output Format

For every executed incident, the runner prints a concise summary panel in the terminal and writes three JSON artifacts to `outputs/`:

1. **`outputs/<incident>_diagnosis.json`** — Structured 12-part Level 01 `DiagnosisReport`:
   - `incident_id`, `summary`, `is_false_alarm`
   - `initial_signal`
   - `failure_class`, `severity`, `severity_justification`
   - `affected_components`, `first_affected_component`
   - `investigation_steps`
   - `evidence` (list of `EV-1`, `EV-2`, … with tool, reference, and sanitized excerpt)
   - `timeline` (chronological events linked to evidence IDs)
   - `hypotheses` (evaluated as `confirmed`, `rejected`, or `inconclusive`)
   - `dependencies` (upstream dependencies & downstream blast radius)
   - `symptom`, `root_cause`, `causal_chain`
   - `confidence_level`, `confidence_score`, `confidence_rationale`
   - `missing_evidence`, `security_flags`
2. **`outputs/<incident>_trace.json`** — Auditable step-by-step record of tools called, read-only mode, arguments, previews, security flags, turns, and wall-clock time.
3. **`outputs/usage_summary.json`** — Model provider, model name, total incidents run, total tool calls, and execution time (for the hackathon Usage Declaration).

---

## 10. Adding a New Failure Class

To support a new failure class without modifying any Python code:
1. Create `playbooks/<new_class>.yaml` with the following keys:
   ```yaml
   failure_class: <new_class>
   description: Short description of the failure domain.
   initial_hypotheses:
     - "Hypothesis 1..."
     - "Hypothesis 2..."
   evidence_to_check:
     - read_logs
     - read_metrics
     - get_recent_changes
     - get_lineage
     - search_past_incidents
   confidence_notes: "Guidance on what constitutes strong vs. weak evidence."
   ```
2. `src/playbooks.py` automatically discovers and loads it on the next run.

---

## 11. Known Limitations

- **Simulated Environment:** Uses local file-based incident bundles to represent platform telemetry, logs, metrics, lineage, and Git history. Live connectors (Airflow, BigQuery, Cloud Logging, GitHub API) can be swapped directly into `src/tools.py` without changing the agent graph.
- **Turn Cap:** The investigation loop is capped at 6 turns (`should_continue` in `src/agent.py`) to keep latency and API cost bounded.
- **Level 01 Scope:** Remediation recommendations, patch diffs, rollback plans, and the human approval gate are intentionally deferred to Level 02.

---

## 12. Security & License

- **No Secrets Committed:** `.env` must remain excluded via `.gitignore`.
- **Open-Source Attribution:** Built with LangGraph, LangChain, Pydantic, PyYAML, python-dotenv, and Rich under their respective open-source licenses.