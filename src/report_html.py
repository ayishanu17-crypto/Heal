import html
from pathlib import Path
from typing import Dict, Any


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""))


def render_approval_html(package: Dict[str, Any], output_path: Path) -> Path:
    d = package["diagnosis"]
    r = package["remediation"]

    badge_color = "#b45309" if d.get("is_false_alarm") else "#b91c1c"
    badge_text = "FALSE ALARM" if d.get("is_false_alarm") else _esc(d.get("severity"))

    changes_html = ""
    for ch in r.get("proposed_changes", []):
        changes_html += f"""
        <div class="card">
          <div class="row">
            <strong>{_esc(ch.get('target_repo'))} / {_esc(ch.get('target_file_or_config'))}</strong>
            <span class="tag">{_esc(ch.get('change_type'))} | NOT APPLIED</span>
          </div>
          <p>{_esc(ch.get('summary'))}</p>
          <pre><code>{_esc(ch.get('proposed_patch'))}</code></pre>
        </div>
        """

    evidence_rows = "".join(
        f"<tr><td>{_esc(e.get('evidence_id'))}</td><td>{_esc(e.get('source_tool'))}</td>"
        f"<td>{_esc(e.get('reference'))}</td><td>{_esc(e.get('excerpt'))}</td></tr>"
        for e in d.get("evidence", [])
    )

    hyp_rows = "".join(
        f"<tr><td>{_esc(h.get('hypothesis_id'))}</td><td>{_esc(h.get('status'))}</td>"
        f"<td>{_esc(h.get('description'))}</td><td>{_esc(h.get('reasoning'))}</td></tr>"
        for h in d.get("hypotheses", [])
    )

    timeline_rows = "".join(
        f"<tr><td>{_esc(t.get('timestamp'))}</td><td>{_esc(t.get('component'))}</td>"
        f"<td>{_esc(t.get('event'))}</td><td>{_esc(t.get('evidence_id'))}</td></tr>"
        for t in d.get("timeline", [])
    )

    sec_flags = ""
    if d.get("security_flags"):
        items = "".join(f"<li>{_esc(f)}</li>" for f in d["security_flags"])
        sec_flags = f'<div class="alert"><strong>Security Flags:</strong><ul>{items}</ul></div>'

    missing_ev = ""
    if d.get("missing_evidence"):
        items = "".join(f"<li>{_esc(m)}</li>" for m in d["missing_evidence"])
        missing_ev = f'<div class="info"><strong>Missing Evidence / Limitations:</strong><ul>{items}</ul></div>'

    risks = "".join(f"<li>{_esc(x)}</li>" for x in r.get("risks", []))
    validation = "".join(f"<li>{_esc(x)}</li>" for x in r.get("validation_plan", []))
    rollback = "".join(f"<li>{_esc(x)}</li>" for x in r.get("rollback_considerations", []))

    doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Approval Package — {_esc(package.get('package_id'))}</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 960px; margin: 28px auto; padding: 0 18px; color: #111827; background: #f9fafb; line-height: 1.5; }}
    h1 {{ margin-bottom: 4px; }}
    .meta {{ color: #4b5563; font-size: 14px; margin-bottom: 18px; }}
    .badge {{ background: {badge_color}; color: #fff; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }}
    .gate {{ background: #eff6ff; border: 1px solid #bfdbfe; padding: 14px 16px; border-radius: 8px; margin: 16px 0; }}
    .card {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 14px 16px; margin: 12px 0; }}
    .row {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .tag {{ background: #fef3c7; color: #92400e; padding: 2px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; }}
    .alert {{ background: #fdf2f8; border: 1px solid #fbcfe8; padding: 10px 14px; border-radius: 8px; margin: 12px 0; }}
    .info {{ background: #ecfeff; border: 1px solid #a5f3fc; padding: 10px 14px; border-radius: 8px; margin: 12px 0; }}
    pre {{ background: #111827; color: #f3f4f6; padding: 12px; border-radius: 6px; overflow-x: auto; font-size: 13px; }}
    details {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 10px 14px; margin: 10px 0; }}
    summary {{ cursor: pointer; font-weight: 600; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }}
    th, td {{ border: 1px solid #e5e7eb; padding: 8px; text-align: left; vertical-align: top; }}
    th {{ background: #f3f4f6; }}
  </style>
</head>
<body>
  <h1>Approval Package: {_esc(package.get('package_id'))} <span class="badge">{badge_text}</span></h1>
  <div class="meta">
    Status: <strong>{_esc(package.get('status'))}</strong> |
    Boundary: <strong>{_esc(package.get('execution_boundary'))}</strong>
  </div>

  <div class="card">
    <p><strong>What broke (Symptom):</strong> {_esc(d.get('symptom'))}</p>
    <p><strong>Why (Root Cause):</strong> {_esc(d.get('root_cause'))}</p>
    <p><strong>Failure Class:</strong> {_esc(d.get('failure_class'))} |
       <strong>Confidence:</strong> {_esc(d.get('confidence_level'))} ({_esc(d.get('confidence_score'))})</p>
    <p><strong>Recommended Action:</strong> {_esc(r.get('action_title'))}</p>
  </div>

  {sec_flags}
  {missing_ev}

  <div class="gate">
    <strong>Human Approval Gate:</strong> Nothing has been modified. Reviewer notes: {_esc(package.get('human_reviewer_notes') or 'None yet')}
  </div>

  <h2>Proposed Changes (Not Applied)</h2>
  {changes_html}

  <div class="card">
    <strong>Risks</strong><ul>{risks}</ul>
    <strong>Validation Plan</strong><ul>{validation}</ul>
    <strong>Rollback Considerations</strong><ul>{rollback}</ul>
  </div>

  <details>
    <summary>Retrieved Evidence ({len(d.get('evidence', []))})</summary>
    <table>
      <tr><th>ID</th><th>Tool</th><th>Reference</th><th>Excerpt</th></tr>
      {evidence_rows}
    </table>
  </details>

  <details>
    <summary>Evaluated Hypotheses ({len(d.get('hypotheses', []))})</summary>
    <table>
      <tr><th>ID</th><th>Status</th><th>Description</th><th>Reasoning</th></tr>
      {hyp_rows}
    </table>
  </details>

  <details>
    <summary>Incident Timeline ({len(d.get('timeline', []))})</summary>
    <table>
      <tr><th>Timestamp</th><th>Component</th><th>Event</th><th>Evidence</th></tr>
      {timeline_rows}
    </table>
  </details>
</body>
</html>
"""
    output_path.write_text(doc, encoding="utf-8")
    return output_path