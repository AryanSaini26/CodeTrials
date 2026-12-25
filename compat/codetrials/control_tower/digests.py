"""Source-free weekly/monthly digest generation (Phase 13).

Renders the Control Tower posture into recurring, executive-readable digests (weekly risk digest,
monthly control report) in Markdown/HTML. Everything is source-free: drift/control/SLO/trend
categories, status buckets, hashes, and reason codes only. No source, names, URLs, paths, secrets,
or fabricated production/revenue/customer claims.
"""

from __future__ import annotations

import html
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
    "proof": "control-tower-proof.json",
}

LIMITATIONS: tuple[str, ...] = (
    "digests_are_source_free_and_use_categories_buckets_and_hashes_only",
    "monitoring_is_local_and_fixture_first_no_live_scan_or_daemon",
    "shows_recorded_posture_evidence_not_global_runtime_safety",
    "no_production_revenue_customer_or_compliance_claims",
)


def _get(artifact: object, key: str, default: str = "unknown") -> str:
    if isinstance(artifact, dict):
        value = cast("dict[str, object]", artifact).get(key)
        if value is not None:
            return str(value)
    return default


def _drift_categories(drift: object) -> list[str]:
    data = cast("dict[str, object]", drift) if isinstance(drift, dict) else {}
    cats: list[str] = []
    for finding in cast("list[object]", data.get("findings", [])):
        if isinstance(finding, dict):
            cats.append(str(cast("dict[str, object]", finding).get("drift_category", "unknown")))
    return sorted(set(cats))


def _failing_controls(controls: object) -> list[str]:
    data = cast("dict[str, object]", controls) if isinstance(controls, dict) else {}
    return sorted({
        str(cast("dict[str, object]", c).get("control_category"))
        for c in cast("list[object]", data.get("controls", []))
        if isinstance(c, dict)
        and str(cast("dict[str, object]", c).get("control_status_bucket")) == "failing"})


def _breached_slos(slo: object) -> list[str]:
    data = cast("dict[str, object]", slo) if isinstance(slo, dict) else {}
    return sorted({
        str(cast("dict[str, object]", s).get("slo_category"))
        for s in cast("list[object]", data.get("slos", []))
        if isinstance(s, dict)
        and str(cast("dict[str, object]", s).get("slo_status_bucket")) == "breached"})


def _recommended_fixes(mobilization: object) -> list[str]:
    data = cast("dict[str, object]", mobilization) if isinstance(mobilization, dict) else {}
    return [
        str(cast("dict[str, object]", a).get("mobilization_category"))
        for a in cast("list[object]", data.get("actions", [])) if isinstance(a, dict)]


def build_digest(
    artifacts: dict[str, object], *, period: str = "weekly", label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free digest data model from a key -> artifact mapping."""
    drift = artifacts.get("drift")
    controls = artifacts.get("controls")
    slo = artifacts.get("slo")
    trends = artifacts.get("trends")
    proof = artifacts.get("proof")

    drift_cats = _drift_categories(drift)
    failing = _failing_controls(controls)
    breached = _breached_slos(slo)
    worst_drift = _get(drift, "worst_drift_severity_bucket", "none")
    proof_status = _get(proof, "proof_status", "unknown")

    digest: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "digest_period_bucket": period,
        "executive_summary": _summary(worst_drift, failing, breached, proof_status),
        "what_changed": _get(trends, "risk_direction", "risk_unchanged"),
        "top_new_risk_categories": drift_cats[:5],
        "resolved_risk_categories": (
            ["risk_improved"] if _get(trends, "risk_direction") == "risk_improved" else []),
        "new_exposure_path_present": "new_unblocked_exposure_path" in drift_cats,
        "blast_radius_change": _get(artifacts.get("snapshot"), "exposure_bucket", "unknown"),
        "control_failure_categories": failing,
        "slo_breach_categories": breached,
        "proof_freshness_bucket": (
            "fresh" if proof_status.endswith("proof_valid") else "stale"),
        "mcp_tool_drift": any(c.startswith("new_mcp") or c == "new_untrusted_mcp_tool"
                              for c in drift_cats),
        "identity_access_drift": any(
            c in ("new_high_risk_agent", "new_stale_authorization", "new_orphaned_agent",
                  "new_overbroad_credential") for c in drift_cats),
        "change_assurance_drift": any(
            c in ("new_agentic_change_without_proof", "new_scanner_evidence_missing")
            for c in drift_cats),
        "recommended_fix_categories": _recommended_fixes(artifacts.get("mobilization")),
        "signed_evidence_proof_status": proof_status,
        "limitations": list(LIMITATIONS),
        "reason_codes": ["CONTROL_TOWER_DIGEST_READY"],
        "reason_code": "CONTROL_TOWER_DIGEST_READY",
    }
    digest["artifact_hash"] = hash_obj(digest)
    if find_forbidden_keys(digest):
        digest["reason_code"] = "CONTROL_TOWER_PRIVACY_VIOLATION"
    return digest


def build_digest_from_store(
    repo_root: object, *, period: str = "weekly", label: str = "local_demo",
) -> dict[str, object]:
    from pathlib import Path

    from codetrials.control_tower.store import load_latest

    root = repo_root if isinstance(repo_root, Path) else Path(str(repo_root))
    artifacts: dict[str, object] = {}
    for key, name in SUMMARY_ARTIFACTS.items():
        payload = load_latest(root, name)
        if isinstance(payload, dict):
            artifacts[key] = cast("dict[str, object]", payload)
    return build_digest(artifacts, period=period, label=label)


def _summary(worst_drift: str, failing: list[str], breached: list[str], proof: str) -> str:
    if worst_drift == "critical" or breached:
        return (
            "Agentic risk posture worsened this period: critical drift or a breached policy SLO "
            "needs attention before the next snapshot.")
    if failing:
        return "One or more continuous controls are failing; review and restore them this period."
    if proof.endswith("proof_valid"):
        return "Agentic risk posture is stable with signed evidence; no critical drift this period."
    return "Agentic risk posture is available with review warnings this period."


def _title(period: str) -> str:
    return "Weekly Agentic Risk Digest" if period == "weekly" else (
        "Monthly Agentic Control Report")


def render_markdown(digest: dict[str, object]) -> str:
    period = str(digest.get("digest_period_bucket", "weekly"))
    lines = [
        f"# {_title(period)}",
        "",
        f"Period: `{period}`",
        f"What changed: `{digest.get('what_changed', 'risk_unchanged')}`",
        f"Proof: `{digest.get('signed_evidence_proof_status', 'unknown')}`",
        "",
        "## Executive summary",
        "",
        str(digest.get("executive_summary", "")),
        "",
        "## Top new risks",
        "",
        *_bullets(digest.get("top_new_risk_categories")),
        "",
        "## Control failures",
        "",
        *_bullets(digest.get("control_failure_categories")),
        "",
        "## SLO breaches",
        "",
        *_bullets(digest.get("slo_breach_categories")),
        "",
        "## Recommended fixes",
        "",
        *_bullets(digest.get("recommended_fix_categories")),
        "",
        "## Signed evidence",
        "",
        f"- proof status: `{digest.get('signed_evidence_proof_status', 'unknown')}`",
        f"- proof freshness: `{digest.get('proof_freshness_bucket', 'unknown')}`",
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in cast("list[object]", digest.get("limitations", []))],
        "",
    ]
    return "\n".join(lines)


def _bullets(values: object) -> list[str]:
    items = [str(v) for v in cast("list[object]", values)] if isinstance(values, list) else []
    return [f"- `{v}`" for v in items] or ["- none"]


def render_html(digest: dict[str, object]) -> str:
    period = str(digest.get("digest_period_bucket", "weekly"))
    sections = [
        ("Top new risks", digest.get("top_new_risk_categories")),
        ("Control failures", digest.get("control_failure_categories")),
        ("SLO breaches", digest.get("slo_breach_categories")),
        ("Recommended fixes", digest.get("recommended_fix_categories")),
    ]
    parts = [
        "<!doctype html>",
        "<html><head><meta charset='utf-8'>",
        f"<title>{html.escape(_title(period))}</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.5}"
        "section{border:1px solid #ddd;border-radius:12px;padding:1rem;margin:1rem 0}"
        "code{background:#f6f8fa;padding:.1rem .25rem;border-radius:4px}</style>",
        "</head><body>",
        f"<h1>{html.escape(_title(period))}</h1>",
        f"<p><strong>Period:</strong> <code>{html.escape(period)}</code> · "
        f"<strong>Proof:</strong> "
        f"<code>{html.escape(str(digest.get('signed_evidence_proof_status')))}</code></p>",
        f"<p>{html.escape(str(digest.get('executive_summary', '')))}</p>",
    ]
    for title, values in sections:
        items = [str(v) for v in cast("list[object]", values)] if isinstance(values, list) else []
        rows = "".join(f"<li><code>{html.escape(v)}</code></li>" for v in items) or "<li>none</li>"
        parts.append(f"<section><h2>{html.escape(title)}</h2><ul>{rows}</ul></section>")
    parts.append("</body></html>")
    return "\n".join(parts)


def explain_digest(digest: object) -> str:
    if not isinstance(digest, dict):
        return "Digest: unknown."
    data = cast("dict[str, object]", digest)
    return (
        f"{_title(str(data.get('digest_period_bucket', 'weekly')))}: what changed "
        f"{data.get('what_changed', 'risk_unchanged')}, proof "
        f"{data.get('signed_evidence_proof_status', 'unknown')}. "
        "Source-free categories and buckets only — no production, revenue, or customer claims."
    )
