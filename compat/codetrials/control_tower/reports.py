"""Source-free Control Tower reports and GitHub artifacts (Phase 16).

Renders the continuous-monitoring posture into an executive Markdown/HTML report, a PR comment,
and a CI check artifact. Everything is source-free: snapshot/drift/control/SLO/trend categories,
status buckets, proof status, reason codes, and artifact hashes only. No source, names, URLs, paths,
secrets, or fabricated claims.
"""

from __future__ import annotations

import html
import json
from typing import cast

from codetrials.control_tower.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"

SUMMARY_ARTIFACTS: dict[str, str] = {
    "snapshot": "posture-snapshot.json",
    "drift": "risk-drift.json",
    "controls": "control-validation-status.json",
    "slo": "policy-slo-status.json",
    "trends": "posture-trends.json",
    "triage": "triage-plan.json",
    "mobilization": "mobilization-plan.json",
    "alert": "alert-preview.json",
    "ticket": "ticket-preview.json",
    "proof": "control-tower-proof.json",
}

REQUIRED_KEYS: tuple[str, ...] = ("snapshot", "drift")

LIMITATIONS: tuple[str, ...] = (
    "reports_are_source_free_and_use_categories_buckets_and_hashes_only",
    "monitoring_is_local_and_fixture_first_no_live_scan_daemon_or_export",
    "shows_recorded_posture_evidence_over_time_not_global_runtime_safety",
    "no_production_revenue_customer_or_compliance_claims",
)


def _get(artifact: object, key: str, default: str = "unknown") -> str:
    if isinstance(artifact, dict):
        value = cast("dict[str, object]", artifact).get(key)
        if value is not None:
            return str(value)
    return default


def _executive_summary(
    worst_drift: str, breached: str, proof_status: str, missing: list[str],
) -> str:
    if missing:
        return (
            "Continuous-monitoring evidence is partial; create the missing source-free artifacts "
            "before relying on the Control Tower result.")
    if worst_drift in ("high", "critical") or breached not in ("0", "unknown", "none"):
        return (
            "Agentic risk posture worsened: elevated drift or a breached policy SLO needs "
            "attention and remediation this period.")
    if proof_status == "control_tower_proof_valid":
        return (
            "Agentic risk posture is stable with signed continuous evidence; no critical drift "
            "this period.")
    return "Agentic risk posture is available with review warnings this period."


def _next_actions(worst_drift: str, failing: str, breached: str, proof_status: str) -> list[str]:
    actions: list[str] = []
    if breached not in ("0", "unknown", "none"):
        actions.append("Remediate the breached policy SLO(s) and re-snapshot.")
    if failing not in ("0", "unknown"):
        actions.append("Restore the failing continuous control(s).")
    if worst_drift in ("high", "critical"):
        actions.append("Mobilize the top triage items (dry-run) and schedule a follow-up snapshot.")
    if not actions:
        actions.append("Keep the recurring snapshot cadence and monitor drift.")
    if proof_status != "control_tower_proof_valid":
        actions.append("Regenerate and verify the continuous-monitoring proof.")
    return actions


def build_report(artifacts: dict[str, object], *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free Control Tower report from a key -> artifact mapping."""
    missing = [key for key in REQUIRED_KEYS if not isinstance(artifacts.get(key), dict)]
    drift = artifacts.get("drift")
    controls = artifacts.get("controls")
    slo = artifacts.get("slo")
    proof = artifacts.get("proof")

    worst_drift = _get(drift, "worst_drift_severity_bucket", "none")
    failing = _get(controls, "failing_count", "0")
    breached = _get(slo, "breached_count", "0")
    proof_status = _get(proof, "proof_status", "control_tower_proof_invalid")

    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "report_status": "partial" if missing else "ready",
        "executive_summary": _executive_summary(worst_drift, breached, proof_status, missing),
        "snapshot_summary": {
            "overall_risk_bucket": _get(artifacts.get("snapshot"), "overall_risk_bucket"),
            "evidence_freshness_bucket": _get(
                artifacts.get("snapshot"), "evidence_freshness_bucket"),
        },
        "drift_summary": {
            "worst_drift_severity_bucket": worst_drift,
            "drift_count": _get(drift, "drift_count", "0"),
        },
        "control_summary": {
            "passing_count": _get(controls, "passing_count", "0"),
            "failing_count": failing,
        },
        "slo_summary": {
            "met_count": _get(slo, "met_count", "0"),
            "breached_count": breached,
        },
        "trends_summary": {
            "risk_direction": _get(artifacts.get("trends"), "risk_direction", "risk_unchanged"),
        },
        "triage_summary": {
            "top_priority_bucket": _get(artifacts.get("triage"), "top_priority_bucket", "low"),
            "item_count": _get(artifacts.get("triage"), "item_count", "0"),
        },
        "mobilization_summary": {
            "action_count": _get(artifacts.get("mobilization"), "action_count", "0"),
        },
        "alert_ticket_summary": {
            "alert_severity_bucket": _get(artifacts.get("alert"), "severity_bucket", "low"),
            "ticket_priority_bucket": _get(artifacts.get("ticket"), "priority_bucket", "low"),
        },
        "proof_summary": {
            "proof_status": proof_status,
            "evidence_bundle_hash": _get(proof, "evidence_bundle_hash"),
        },
        "next_actions": _next_actions(worst_drift, failing, breached, proof_status),
        "missing_artifacts": missing,
        "limitations": list(LIMITATIONS),
        "reason_codes": ["CONTROL_TOWER_REPORT_READY"],
        "reason_code": "CONTROL_TOWER_REPORT_READY",
    }
    report["artifact_hash"] = hash_obj(report)
    if find_forbidden_keys(report):
        report["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return report


def build_report_from_store(repo_root: object, *, label: str = "local_demo") -> dict[str, object]:
    from pathlib import Path

    from codetrials.control_tower.store import load_latest

    root = repo_root if isinstance(repo_root, Path) else Path(str(repo_root))
    artifacts: dict[str, object] = {}
    for key, name in SUMMARY_ARTIFACTS.items():
        payload = load_latest(root, name)
        if isinstance(payload, dict):
            artifacts[key] = cast("dict[str, object]", payload)
    return build_report(artifacts, label=label)


def _md_dict(payload: object) -> str:
    if not isinstance(payload, dict):
        return ""
    data = cast("dict[str, object]", payload)
    return "\n".join(f"- `{key}`: `{value}`" for key, value in data.items())


def render_markdown(report: dict[str, object]) -> str:
    lines = [
        "# Control Tower Report",
        "",
        f"Status: `{report.get('report_status', 'unknown')}`",
        f"Proof status: `{_get(report.get('proof_summary'), 'proof_status')}`",
        "",
        "## Executive summary",
        "",
        str(report.get("executive_summary", "")),
        "",
        "## Snapshot",
        "",
        _md_dict(report.get("snapshot_summary")),
        "",
        "## Risk drift",
        "",
        _md_dict(report.get("drift_summary")),
        "",
        "## Control validation",
        "",
        _md_dict(report.get("control_summary")),
        "",
        "## Policy SLO status",
        "",
        _md_dict(report.get("slo_summary")),
        "",
        "## Trends and triage",
        "",
        _md_dict(report.get("trends_summary")),
        "",
        _md_dict(report.get("triage_summary")),
        "",
        "## Mobilization and alerts/tickets",
        "",
        _md_dict(report.get("mobilization_summary")),
        "",
        _md_dict(report.get("alert_ticket_summary")),
        "",
        "## Proof",
        "",
        _md_dict(report.get("proof_summary")),
        "",
        "## Next actions",
        "",
        *[f"- {action}" for action in cast("list[object]", report.get("next_actions", []))],
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in cast("list[object]", report.get("limitations", []))],
        "",
    ]
    return "\n".join(lines)


def render_html(report: dict[str, object]) -> str:
    sections = [
        ("Snapshot", report.get("snapshot_summary")),
        ("Risk drift", report.get("drift_summary")),
        ("Control validation", report.get("control_summary")),
        ("Policy SLO status", report.get("slo_summary")),
        ("Trends", report.get("trends_summary")),
        ("Triage", report.get("triage_summary")),
        ("Mobilization", report.get("mobilization_summary")),
        ("Alerts/tickets", report.get("alert_ticket_summary")),
        ("Proof", report.get("proof_summary")),
    ]
    return "\n".join([
        "<!doctype html>",
        "<html><head><meta charset='utf-8'>",
        "<title>Control Tower Report</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.5}"
        "section{border:1px solid #ddd;border-radius:12px;padding:1rem;margin:1rem 0}"
        "code{background:#f6f8fa;padding:.1rem .25rem;border-radius:4px}</style>",
        "</head><body>",
        "<h1>Control Tower Report</h1>",
        f"<p><strong>Status:</strong> <code>{html.escape(str(report.get('report_status')))}</code>"
        f" · <strong>Proof:</strong> "
        f"<code>{html.escape(_get(report.get('proof_summary'), 'proof_status'))}</code></p>",
        f"<p>{html.escape(str(report.get('executive_summary', '')))}</p>",
        *[
            "<section><h2>" + html.escape(title) + "</h2><pre>"
            + html.escape(json.dumps(data, indent=2, sort_keys=True))
            + "</pre></section>"
            for title, data in sections
        ],
        "<section><h2>Next actions</h2><ul>",
        *[f"<li>{html.escape(str(a))}</li>"
          for a in cast("list[object]", report.get("next_actions", []))],
        "</ul></section>",
        "</body></html>",
    ])


def build_pr_comment(report: dict[str, object]) -> str:
    drift = cast("dict[str, object]", report.get("drift_summary", {}))
    slo = cast("dict[str, object]", report.get("slo_summary", {}))
    lines = [
        "## Control Tower",
        "",
        f"- Status: `{report.get('report_status', 'unknown')}`",
        f"- Worst drift: `{drift.get('worst_drift_severity_bucket', 'none')}`",
        f"- SLO breaches: `{slo.get('breached_count', '0')}`",
        f"- Proof: `{_get(report.get('proof_summary'), 'proof_status')}`",
        "",
        "### Next actions",
        "",
        *[f"- {a}" for a in cast("list[object]", report.get("next_actions", []))],
        "",
        "_Source-free: categories, buckets, and hashes only. Monitoring is local; exports and "
        "remediation are dry-run and confirm-gated._",
        "",
    ]
    return "\n".join(lines)


def build_check(report: dict[str, object]) -> dict[str, object]:
    drift = cast("dict[str, object]", report.get("drift_summary", {}))
    slo = cast("dict[str, object]", report.get("slo_summary", {}))
    proof_status = _get(report.get("proof_summary"), "proof_status")
    missing = cast("list[object]", report.get("missing_artifacts", []))
    conclusion = _check_conclusion(
        str(drift.get("worst_drift_severity_bucket", "none")),
        str(slo.get("breached_count", "0")), proof_status, missing)
    check: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": report.get("label", "local_demo"),
        "conclusion": conclusion,
        "worst_drift_severity_bucket": str(drift.get("worst_drift_severity_bucket", "none")),
        "proof_status": proof_status,
        "summary": report.get("executive_summary", ""),
        "action_items": list(cast("list[object]", report.get("next_actions", []))),
        "reason_codes": ["CONTROL_TOWER_REPORT_READY"],
        "reason_code": "CONTROL_TOWER_REPORT_READY",
    }
    check["artifact_hash"] = hash_obj(check)
    if find_forbidden_keys(check):
        check["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return check


def _check_conclusion(
    worst_drift: str, breached: str, proof_status: str, missing: list[object],
) -> str:
    if missing or proof_status != "control_tower_proof_valid":
        return "neutral"
    if worst_drift == "critical" or breached not in ("0", "unknown", "none"):
        return "failure"
    if worst_drift == "high":
        return "action_required"
    return "success"
