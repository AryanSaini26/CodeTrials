# ruff: noqa: E501
"""Stable JSON and self-contained offline HTML report rendering."""

from __future__ import annotations

import html
import json
from dataclasses import asdict

from codetrials.results import RunResult
from codetrials.storage import ArtifactStore


def write_reports(store: ArtifactStore, result: RunResult) -> None:
    store.write_text("report.json", render_json_report(result), kind="report_json")
    store.write_text("report.html", render_html_report(result), kind="report_html")


def render_json_report(result: RunResult) -> str:
    return json.dumps(_result_payload(result), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def render_html_report(result: RunResult) -> str:
    score = result.score
    finding_rows = "".join(
        "<tr>"
        f"<td>{_escape(finding.severity)}</td>"
        f"<td>{_escape(finding.category)}</td>"
        f"<td>{_escape(finding.file_path or '—')}</td>"
        f"<td>{_escape(finding.message)}</td>"
        f"<td>{'yes' if finding.blocking else 'no'}</td>"
        "</tr>"
        for finding in result.findings
    ) or '<tr><td colspan="5">No findings</td></tr>'
    verification_rows = "".join(
        "<tr>"
        f"<td>{_escape(item.name)}</td>"
        f"<td>{'required' if item.required else 'optional'}</td>"
        f"<td>{_escape(item.visibility)}</td>"
        f"<td>{item.weight:g}</td>"
        f"<td>{'passed' if item.passed else 'failed'} (expects {_escape(item.expected)})</td>"
        f"<td>{item.command.duration_ms} ms</td>"
        "</tr>"
        for item in result.verifications
    ) or '<tr><td colspan="6">No verification steps ran</td></tr>'
    validation_section = _validation_section(result)
    changed_files = "".join(f"<li>{_escape(path)}</li>" for path in result.diff.files)
    if not changed_files:
        changed_files = "<li>No changed files</li>"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CodeTrials · {_escape(result.agent_name)} · {_escape(result.task_id)}</title>
  <style>
    :root {{ color-scheme: light dark; font-family: Inter, ui-sans-serif, system-ui, sans-serif; }}
    body {{ margin: 0 auto; max-width: 1100px; padding: 2rem; line-height: 1.5; }}
    header, section {{ border: 1px solid #7f8c8d55; border-radius: 12px; padding: 1.25rem; margin: 1rem 0; }}
    .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 1rem; }}
    .metric {{ background: #7f8c8d18; border-radius: 8px; padding: .8rem; }}
    .metric strong {{ display: block; font-size: 1.5rem; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ border-bottom: 1px solid #7f8c8d55; padding: .6rem; text-align: left; vertical-align: top; }}
    pre {{ overflow: auto; background: #111; color: #eee; padding: 1rem; border-radius: 8px; }}
    .status {{ text-transform: uppercase; font-weight: 700; }}
    a {{ color: #4d9cff; }}
  </style>
</head>
<body>
  <header>
    <p>CodeTrials run <code>{_escape(result.run_id)}</code></p>
    <h1>{_escape(result.task_title)}</h1>
    <p>Agent <strong>{_escape(result.agent_name)}</strong> · Suite {_escape(result.suite_name)}</p>
  </header>
  <section class="summary">
    <div class="metric"><span>Status</span><strong class="status">{result.status}</strong></div>
    <div class="metric"><span>Grade</span><strong>{score.grade}</strong></div>
    <div class="metric"><span>Score</span><strong>{score.final_score:.2f}</strong></div>
    <div class="metric"><span>Duration</span><strong>{result.duration_ms} ms</strong></div>
    <div class="metric"><span>Files changed</span><strong>{result.diff.files_changed}</strong></div>
    <div class="metric"><span>Risk penalty</span><strong>{score.risk_penalty:.0f}</strong></div>
    <div class="metric"><span>Sandbox</span><strong>{_escape(result.sandbox)}</strong></div>
  </section>
  <section>
    <h2>Score breakdown</h2>
    <table><thead><tr><th>Verification</th><th>Task</th><th>Scope</th><th>Efficiency</th><th>Artifacts</th></tr></thead>
    <tbody><tr><td>{score.verification_score:.3f}</td><td>{score.task_score:.3f}</td><td>{score.scope_score:.3f}</td><td>{score.efficiency_score:.3f}</td><td>{score.artifact_score:.3f}</td></tr></tbody></table>
  </section>
  {validation_section}
  <section>
    <h2>Verification</h2>
    <table><thead><tr><th>Name</th><th>Requirement</th><th>Visibility</th><th>Weight</th><th>Result</th><th>Duration</th></tr></thead><tbody>{verification_rows}</tbody></table>
  </section>
  <section>
    <h2>Findings</h2>
    <table><thead><tr><th>Severity</th><th>Category</th><th>File</th><th>Message</th><th>Blocking</th></tr></thead><tbody>{finding_rows}</tbody></table>
  </section>
  <section>
    <h2>Diff</h2>
    <p>+{result.diff.lines_added} / -{result.diff.lines_deleted} · {result.diff.binary_files} binary</p>
    <ul>{changed_files}</ul>
    <p><a href="diff.patch">Open raw patch</a> · <a href="manifest.json">Open artifact manifest</a></p>
    <pre>{_escape(result.diff.patch or 'No patch produced.')}</pre>
  </section>
</body>
</html>
"""


def _validation_section(result: RunResult) -> str:
    if (
        not result.baseline_evaluated
        and not result.reference_evaluated
        and not result.differential_evaluated
    ):
        return ""
    rows: list[str] = []
    if result.baseline_evaluated:
        verdict = "valid" if result.baseline_valid else "INVALID"
        detail = _escape(result.baseline_invalid_reason or "expectations met")
        rows.append(f"<tr><td>Baseline (pre-change)</td><td>{verdict}</td><td>{detail}</td></tr>")
    rows.append(
        "<tr><td>Agent attempt</td>"
        f"<td>{_escape(result.status)}</td>"
        f"<td>score {result.score.final_score:.2f}</td></tr>"
    )
    if result.reference_evaluated:
        verdict = "passed" if result.reference_passed else "did not pass"
        rows.append(
            f"<tr><td>Reference ({_escape(result.reference_ref or '—')})</td>"
            f"<td>{verdict}</td><td>known-good solution</td></tr>"
        )
    if result.differential_evaluated:
        diverged = result.differential_divergence_count
        verdict = "matches reference" if diverged == 0 else f"{diverged} divergence(s)"
        rows.append(
            "<tr><td>Differential probes</td>"
            f"<td>{_escape(verdict)}</td>"
            f"<td>{result.differential_hidden_divergence_count} hidden divergence(s)</td></tr>"
        )
    return (
        "<section><h2>Validation</h2>"
        "<table><thead><tr><th>Stage</th><th>Outcome</th><th>Detail</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></section>"
    )


def _result_payload(result: RunResult) -> dict[str, object]:
    return {
        "agent": result.agent_name,
        "artifacts": {"directory": result.artifact_directory, "manifest": "manifest.json"},
        "base_commit": result.base_commit,
        "diff": {
            "binary_files": result.diff.binary_files,
            "files": list(result.diff.files),
            "files_changed": result.diff.files_changed,
            "lines_added": result.diff.lines_added,
            "lines_deleted": result.diff.lines_deleted,
            "patch": "diff.patch",
        },
        "duration_ms": result.duration_ms,
        "cost": {
            "available": result.cost_available,
            "estimated_usd": result.estimated_cost_usd,
        },
        "error": result.error,
        "findings": [asdict(finding) for finding in result.findings],
        "run_id": result.run_id,
        "sandbox": result.sandbox,
        "schema_version": "0.1",
        "score": asdict(result.score),
        "status": result.status,
        "suite": result.suite_name,
        "task": {"id": result.task_id, "title": result.task_title},
        "validation": {
            "baseline_evaluated": result.baseline_evaluated,
            "baseline_valid": result.baseline_valid,
            "baseline_invalid_reason": result.baseline_invalid_reason,
            "reference_evaluated": result.reference_evaluated,
            "reference_passed": result.reference_passed,
            "reference_ref": result.reference_ref,
            "differential_evaluated": result.differential_evaluated,
            "differential_divergence_count": result.differential_divergence_count,
            "differential_hidden_divergence_count": result.differential_hidden_divergence_count,
        },
        "verification": [
            {
                "duration_ms": item.command.duration_ms,
                "exit_code": item.command.exit_code,
                "expected": item.expected,
                "meets_expectation": item.meets_expectation,
                "name": item.name,
                "passed": item.passed,
                "required": item.required,
                "timed_out": item.command.timed_out,
                "visibility": item.visibility,
                "weight": item.weight,
            }
            for item in result.verifications
        ],
        "worktree_path": result.worktree_path,
    }


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)
