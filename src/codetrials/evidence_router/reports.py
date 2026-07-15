"""Evidence Router bundle and report (Phase 18).

Builds a buyer/security-review friendly, source-free Evidence Router bundle and renders it as HTML
and Markdown. Public artifacts carry categories, buckets, hashes, reason codes, and signatures only.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"

_REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "finding", "routing_decision", "export_proof")


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def build_bundle(
    *,
    finding: object = None,
    evidence: object = None,
    decision: object = None,
    ocsf_event: object = None,
    ecs_event: object = None,
    previews: dict[str, object] | None = None,
    export_proof: object = None,
    health: object = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free Evidence Router evidence bundle."""
    preview_hashes = [
        {"destination_category": _get(preview, "destination_category"),
         "payload_hash": _get(preview, "payload_hash")}
        for preview in (previews or {}).values()]
    present = {
        "finding": finding is not None,
        "routing_evidence": evidence is not None,
        "routing_decision": decision is not None,
        "ocsf_event": ocsf_event is not None,
        "ecs_event": ecs_event is not None,
        "export_proof": export_proof is not None,
    }
    missing_required = [name for name in _REQUIRED_ARTIFACTS
                        if not present.get(name if name != "finding" else "finding", False)]
    status = "complete" if not missing_required else "incomplete"
    bundle: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "evidence_status": status,
        "finding_hash": _get(finding, "finding_hash"),
        "routing_evidence_hash": _get(evidence, "routing_evidence_hash"),
        "routing_decision_hash": _get(decision, "routing_decision_hash"),
        "route_state": _get(decision, "route_state"),
        "destination_profile": _get(decision, "destination_profile"),
        "destination_category": _get(decision, "destination_category"),
        "ocsf_event_hash": _get(ocsf_event, "payload_hash"),
        "ecs_event_hash": _get(ecs_event, "payload_hash"),
        "preview_payload_hashes": preview_hashes,
        "export_proof_status": _get(export_proof, "proof_status"),
        "export_proof_signature": _get(export_proof, "proof_signature"),
        "privacy_status_bucket": _get(export_proof, "privacy_status_bucket", "passed"),
        "integration_state": _get(health, "state"),
        "missing_required_artifacts": missing_required,
        "reason_codes": (
            ["ROUTER_REPORT_READY"] if status == "complete" else ["ROUTER_EVIDENCE_MISSING"]),
        "limitations": [
            "bundle_is_source_free_categories_buckets_hashes_and_signatures_only",
            "proof_verifies_what_would_be_routed_not_global_safety",
        ],
    }
    bundle["artifact_hash"] = hash_obj({k: v for k, v in bundle.items() if k != "artifact_hash"})
    if find_forbidden_keys(bundle):
        bundle["reason_codes"] = ["ROUTER_PRIVACY_VIOLATION"]
    return bundle


def build_report(bundle: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a report model over a bundle (executive summary + sections)."""
    data = cast("dict[str, object]", bundle) if isinstance(bundle, dict) else {}
    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "title": "CodeTrials Evidence Router report",
        "executive_summary": (
            "Source-free, proof-backed agentic risk evidence routed into enterprise security and "
            "engineering workflows. Categories, buckets, hashes, and signatures only."),
        "finding_summary": {
            "finding_hash": data.get("finding_hash", "unknown"),
            "route_state": data.get("route_state", "unknown"),
        },
        "evidence_proof_summary": {
            "routing_evidence_hash": data.get("routing_evidence_hash", "unknown"),
            "export_proof_status": data.get("export_proof_status", "unknown"),
        },
        "destination_routing": {
            "destination_profile": data.get("destination_profile", "unknown"),
            "destination_category": data.get("destination_category", "unknown"),
        },
        "normalization": {
            "ocsf_event_hash": data.get("ocsf_event_hash", "unknown"),
            "ecs_event_hash": data.get("ecs_event_hash", "unknown"),
        },
        "preview_summary": data.get("preview_payload_hashes", {}),
        "privacy_validation": data.get("privacy_status_bucket", "passed"),
        "export_proof": {
            "status": data.get("export_proof_status", "unknown"),
            "signature": data.get("export_proof_signature", "unknown"),
        },
        "limitations": [
            "report_is_source_free",
            "no_compliance_customer_or_revenue_claims",
        ],
        "next_actions": [
            "verify_export_proof",
            "wire_previews_into_your_own_transports_dry_run_first",
        ],
        "reason_codes": ["ROUTER_REPORT_READY"],
    }
    report["artifact_hash"] = hash_obj({k: v for k, v in report.items() if k != "artifact_hash"})
    if find_forbidden_keys(report):
        report["reason_codes"] = ["ROUTER_PRIVACY_VIOLATION"]
    return report


def render_markdown(report: object) -> str:
    data = cast("dict[str, object]", report) if isinstance(report, dict) else {}
    routing = cast("dict[str, object]", data.get("destination_routing", {}))
    proof = cast("dict[str, object]", data.get("export_proof", {}))
    lines = [
        f"# {data.get('title', 'CodeTrials Evidence Router report')}",
        "",
        str(data.get("executive_summary", "")),
        "",
        "## Destination routing",
        f"- Profile: `{routing.get('destination_profile', 'unknown')}`",
        f"- Category: `{routing.get('destination_category', 'unknown')}`",
        "",
        "## Export proof",
        f"- Status: `{proof.get('status', 'unknown')}`",
        f"- Privacy validation: `{data.get('privacy_validation', 'passed')}`",
        "",
        "## Limitations",
    ]
    lines.extend(f"- {item}" for item in cast("list[str]", data.get("limitations", [])))
    lines.extend(["", "## Next actions"])
    lines.extend(f"- {item}" for item in cast("list[str]", data.get("next_actions", [])))
    return "\n".join(lines) + "\n"


def render_html(report: object) -> str:
    data = cast("dict[str, object]", report) if isinstance(report, dict) else {}
    routing = cast("dict[str, object]", data.get("destination_routing", {}))
    proof = cast("dict[str, object]", data.get("export_proof", {}))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Evidence Router report</title></head><body>"
        f"<h1>{html.escape(str(data.get('title', 'CodeTrials Evidence Router report')))}</h1>"
        f"<p>{html.escape(str(data.get('executive_summary', '')))}</p>"
        "<h2>Destination routing</h2>"
        f"<p>Profile: <code>{html.escape(str(routing.get('destination_profile', 'unknown')))}"
        f"</code> · Category: <code>"
        f"{html.escape(str(routing.get('destination_category', 'unknown')))}</code></p>"
        "<h2>Export proof</h2>"
        f"<p>Status: <code>{html.escape(str(proof.get('status', 'unknown')))}</code> · "
        f"Privacy: <code>{html.escape(str(data.get('privacy_validation', 'passed')))}</code></p>"
        "<p><em>Source-free: categories, buckets, hashes, and signatures only. "
        "local_demo.</em></p>"
        "</body></html>\n"
    )
