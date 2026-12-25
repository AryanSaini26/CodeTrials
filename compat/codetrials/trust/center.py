"""Customer-facing Trust Center (Phase 17).

Renders a redacted, customer-facing Trust Center (HTML/markdown/package) from the trust artifacts.
Public-safe: categories, buckets, and framework readiness only — no raw internal data, no
certification claims.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import cast

from codetrials.trust.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"

CENTER_SECTIONS: tuple[str, ...] = (
    "ai_agent_governance_summary",
    "approved_agent_categories",
    "tool_and_mcp_governance",
    "credential_governance",
    "dataflow_governance",
    "human_oversight",
    "skillchain_governance",
    "workgraph_oversight",
    "gateway_enforcement",
    "adr_monitoring",
    "redteam_validation",
    "incident_response",
    "audit_evidence",
    "framework_readiness",
    "limitations",
    "proof_verification",
)

# Section -> the control(s) whose status the section summarizes.
_SECTION_CONTROLS: dict[str, tuple[str, ...]] = {
    "approved_agent_categories": ("approved_agent_control", "agent_inventory_control"),
    "tool_and_mcp_governance": ("tool_inventory_control", "mcp_attestation_control"),
    "credential_governance": ("credential_scope_control", "credential_revocation_control"),
    "dataflow_governance": ("dataflow_control",),
    "human_oversight": ("human_approval_control",),
    "skillchain_governance": ("skillchain_signature_control", "skillchain_revocation_control"),
    "workgraph_oversight": ("workgraph_oversight_control",),
    "gateway_enforcement": ("gateway_enforcement_control",),
    "adr_monitoring": ("adr_monitoring_control",),
    "redteam_validation": ("redteam_validation_control",),
    "incident_response": ("incident_response_control",),
    "audit_evidence": ("audit_log_integrity_control", "proof_verification_control"),
}

_STATUS_LABEL = {
    "satisfied": "In place", "stale": "In place (evidence refresh due)",
    "partial": "Partial", "missing": "Not evidenced", "unknown": "Unknown"}


def build_center_data(artifacts: dict[str, object]) -> dict[str, object]:
    """Assemble redacted, customer-facing Trust Center data."""
    evaluation = cast("dict[str, object]", artifacts.get("control-evaluation.json", {}) or {})
    score = cast("dict[str, object]", artifacts.get("trust-score.json", {}) or {})
    framework = cast("dict[str, object]", artifacts.get("framework-map.json", {}) or {})
    gaps = cast("dict[str, object]", artifacts.get("gap-analysis.json", {}) or {})
    proof_raw = artifacts.get("trust-proof.json")

    statuses = {
        str(r.get("control_id")): str(r.get("status"))
        for r in cast("list[dict[str, object]]", evaluation.get("results", []) or [])}

    sections: dict[str, str] = {}
    for section in CENTER_SECTIONS:
        controls = _SECTION_CONTROLS.get(section)
        if controls:
            labels = [_STATUS_LABEL.get(statuses.get(c, "unknown"), "Unknown") for c in controls]
            sections[section] = "In place" if all(
                s.startswith("In place") for s in labels) else labels[0]

    proof_valid = False
    if isinstance(proof_raw, dict):
        from codetrials.trust.proof import proof_from_dict, verify_proof

        proof_valid = verify_proof(proof_from_dict(cast("dict[str, object]", proof_raw)))

    limitations = [
        "This Trust Center reflects local, evidence-backed governance signals; it is not a "
        "certification, audit, or compliance attestation.",
    ]
    gap_count = int(cast("int", gaps.get("gap_count", 0)))
    if gap_count:
        limitations.append(f"{gap_count} governance gap(s) are being remediated.")

    data: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_center",
        "state": "trust_center_ready",
        "trust_score_bucket": score.get("overall_bucket", "unknown"),
        "trust_score_confidence": score.get("confidence", "low"),
        "sections": sections,
        "framework_readiness": {
            str(framework.get("framework_id", "unknown")): framework.get("state", "unknown")},
        "limitations": limitations,
        "proof_verification": "valid" if proof_valid else "not verified",
        "reason_codes": ["TRUST_CENTER_READY"],
    }
    data["center_hash"] = hash_obj(sections)
    data["center_id"] = make_id("cttrustcenter", data["center_hash"])
    if find_forbidden_keys(data):  # pragma: no cover - defensive
        data["sections"] = {}
        data["redaction_applied"] = True
    return data


def render_html(data: dict[str, object]) -> str:
    sections = cast("dict[str, str]", data.get("sections", {}) or {})
    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in sections.items())
    limitations = cast("list[object]", data.get("limitations", []) or [])
    lim = "".join(f"<li>{html.escape(str(x))}</li>" for x in limitations)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials AI Agent Trust Center</title></head><body>"
        "<h1>AI Agent Trust Center</h1>"
        f"<p>Trust posture: <strong>{html.escape(str(data.get('trust_score_bucket')))}</strong> "
        f"(confidence {html.escape(str(data.get('trust_score_confidence')))}).</p>"
        f"<p>Proof verification: {html.escape(str(data.get('proof_verification')))}.</p>"
        "<h2>Governance areas</h2>"
        "<table border='1' cellpadding='6'><tr><th>Area</th><th>Status</th></tr>"
        f"{rows}</table>"
        f"<h2>Limitations</h2><ul>{lim}</ul>"
        "<p><em>Public-safe, customer-facing. Not a certification, audit, or compliance claim.</em>"
        "</p></body></html>\n")


def render_markdown(data: dict[str, object]) -> str:
    sections = cast("dict[str, str]", data.get("sections", {}) or {})
    lines = [
        "# AI Agent Trust Center",
        "",
        f"Trust posture: **{data.get('trust_score_bucket')}** "
        f"(confidence {data.get('trust_score_confidence')})",
        f"Proof verification: {data.get('proof_verification')}",
        "",
        "## Governance areas",
        "",
    ]
    for area, status in sections.items():
        lines.append(f"- **{area}:** {status}")
    lines.extend(["", "## Limitations", ""])
    for limitation in cast("list[object]", data.get("limitations", []) or []):
        lines.append(f"- {limitation}")
    lines.extend(
        ["", "_Public-safe, customer-facing. Not a certification, audit, or compliance claim._"])
    return "\n".join(lines) + "\n"


def generate_package(data: dict[str, object], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "trust-center.html").write_text(render_html(data), encoding="utf-8")
    (out_dir / "trust-center.md").write_text(render_markdown(data), encoding="utf-8")
    (out_dir / "trust-center.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "README.md").write_text(
        "# AI Agent Trust Center package\n\n"
        "Public-safe, customer-facing governance evidence. Not a certification, audit, or "
        "compliance claim. All data is local and evidence-backed.\n", encoding="utf-8")
    return out_dir
