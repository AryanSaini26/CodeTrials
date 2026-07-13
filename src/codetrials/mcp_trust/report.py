"""Source-free MCP Trust reports, PR comments, and check artifacts."""

from __future__ import annotations

import html
import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from codetrials.change.common import hash_obj
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact
from codetrials.mcp_trust.store import load_latest

SCHEMA_VERSION = "3.5"

SUMMARY_ARTIFACTS: dict[str, str] = {
    "inventory": "normalized-mcp-inventory.json",
    "auth": "mcp-auth-posture.json",
    "oauth": "mcp-oauth-posture.json",
    "descriptor": "tool-descriptor-risk.json",
    "drift": "tool-drift-risk.json",
    "permission": "tool-permission-risk.json",
    "attestation": "capability-attestation.json",
    "policy_decision": "mcp-policy-decision.json",
    "mcp_bom": "mcp-bom.json",
    "proof": "mcp-trust-proof.json",
}


class McpTrustReportModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    report_status: Literal["ready", "partial"]
    executive_summary: str
    inventory_summary: dict[str, object] = Field(default_factory=dict)
    auth_oauth_summary: dict[str, object] = Field(default_factory=dict)
    descriptor_risk_summary: dict[str, object] = Field(default_factory=dict)
    drift_risk_summary: dict[str, object] = Field(default_factory=dict)
    permission_risk_summary: dict[str, object] = Field(default_factory=dict)
    attestation_summary: dict[str, object] = Field(default_factory=dict)
    policy_summary: dict[str, object] = Field(default_factory=dict)
    bom_summary: dict[str, object] = Field(default_factory=dict)
    proof_summary: dict[str, object] = Field(default_factory=dict)
    next_actions: list[str] = Field(default_factory=list)
    missing_artifacts: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    artifact_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_report(self) -> McpTrustReportModel:
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


class McpTrustCheckArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.5"] = SCHEMA_VERSION
    generated_at: str
    label: str
    conclusion: Literal["success", "failure", "neutral", "action_required"]
    policy_decision: str
    proof_status: str
    summary: str
    action_items: list[str] = Field(default_factory=list)
    artifact_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_check(self) -> McpTrustCheckArtifact:
        if not self.artifact_hash:
            raise ValueError("artifact_hash is required")
        return self

    def to_public_dict(self) -> dict[str, object]:
        return self.model_dump(mode="json")


def build_report_model(repo_root: Path) -> McpTrustReportModel:
    artifacts, missing = _load_summary_artifacts(repo_root)
    policy_decision = (
        _string(artifacts.get("policy_decision"), "policy_decision", default="unknown")
        or "unknown"
    )
    proof_status = _string(artifacts.get("proof"), "proof_status", default="unknown") or "unknown"
    executive_summary = _executive_summary(policy_decision, proof_status, missing)
    report = McpTrustReportModel(
        generated_at=_now(),
        label=_label(artifacts),
        report_status="partial" if missing else "ready",
        executive_summary=executive_summary,
        inventory_summary={
            "server_category": _string(artifacts.get("inventory"), "server_category"),
            "transport_category": _string(artifacts.get("inventory"), "transport_category"),
            "tool_count": len(_list(artifacts.get("inventory"), "tool_hashes")),
            "tool_categories": _list(artifacts.get("inventory"), "tool_categories"),
        },
        auth_oauth_summary={
            "auth_posture_bucket": _string(artifacts.get("auth"), "auth_posture_bucket"),
            "auth_risk_bucket": _string(artifacts.get("auth"), "risk_bucket"),
            "oauth_posture_bucket": _string(artifacts.get("oauth"), "oauth_posture_bucket"),
            "oauth_risk_bucket": _string(artifacts.get("oauth"), "risk_bucket"),
        },
        descriptor_risk_summary={
            "descriptor_risk_bucket": _string(
                artifacts.get("descriptor"),
                "descriptor_risk_bucket",
            ),
            "risk_categories": _list(artifacts.get("descriptor"), "risk_categories"),
        },
        drift_risk_summary={
            "rug_pull_risk_bucket": _string(artifacts.get("drift"), "rug_pull_risk_bucket"),
            "permission_delta_bucket": _string(
                artifacts.get("drift"),
                "permission_delta_bucket",
            ),
        },
        permission_risk_summary={
            "permission_risk_bucket": _string(
                artifacts.get("permission"),
                "permission_risk_bucket",
            ),
            "risk_categories": _list(artifacts.get("permission"), "risk_categories"),
            "data_flow_categories": _list(artifacts.get("permission"), "data_flow_categories"),
        },
        attestation_summary={
            "attestation_status_bucket": _string(
                artifacts.get("attestation"),
                "attestation_status_bucket",
            ),
            "signature_status_bucket": _string(
                artifacts.get("attestation"),
                "signature_status_bucket",
            ),
            "freshness_bucket": _string(artifacts.get("attestation"), "freshness_bucket"),
        },
        policy_summary={
            "policy_decision": policy_decision,
            "risk_bucket": _string(artifacts.get("policy_decision"), "risk_bucket"),
            "evidence_bucket": _string(artifacts.get("policy_decision"), "evidence_bucket"),
        },
        bom_summary={
            "bom_status": _string(artifacts.get("mcp_bom"), "bom_status"),
            "tool_count": len(_list(artifacts.get("mcp_bom"), "tool_hashes")),
            "missing_artifacts": _list(artifacts.get("mcp_bom"), "missing_artifacts"),
        },
        proof_summary={
            "proof_status": proof_status,
            "covered_artifact_count": len(
                _mapping(artifacts.get("proof"), "covered_artifact_hashes"),
            ),
        },
        next_actions=_next_actions(policy_decision, proof_status, missing),
        missing_artifacts=missing,
        limitations=[
            "reports_are_source_free_and_use_hashes_buckets_categories_and_reason_codes_only",
            "proof_verification_covers_recorded_artifacts_not_global_runtime_safety",
        ],
        artifact_hash="pending",
        reason_codes=["MCP_REPORT_READY"],
    )
    data = report.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_report_mapping(cast("Mapping[object, object]", data))


def render_markdown_report(report: McpTrustReportModel) -> str:
    payload = report.to_public_dict()
    assert_mcp_public_artifact(payload, source="mcp-trust-report.md")
    lines = [
        "# MCP Trust Report",
        "",
        f"Status: `{report.report_status}`",
        f"Policy decision: `{report.policy_summary.get('policy_decision', 'unknown')}`",
        f"Proof status: `{report.proof_summary.get('proof_status', 'unknown')}`",
        "",
        "## Executive summary",
        "",
        report.executive_summary,
        "",
        "## Inventory summary",
        "",
        _markdown_dict(report.inventory_summary),
        "",
        "## Auth and OAuth posture",
        "",
        _markdown_dict(report.auth_oauth_summary),
        "",
        "## Descriptor, drift, and permission risk",
        "",
        _markdown_dict(report.descriptor_risk_summary),
        "",
        _markdown_dict(report.drift_risk_summary),
        "",
        _markdown_dict(report.permission_risk_summary),
        "",
        "## Attestation, policy, MCP-BOM, and proof",
        "",
        _markdown_dict(report.attestation_summary),
        "",
        _markdown_dict(report.policy_summary),
        "",
        _markdown_dict(report.bom_summary),
        "",
        _markdown_dict(report.proof_summary),
        "",
        "## Next actions",
        "",
        *[f"- {action}" for action in report.next_actions],
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in report.limitations],
        "",
    ]
    text = "\n".join(lines)
    assert_mcp_public_artifact(text, source="mcp-trust-report.md")
    return text


def render_html_report(report: McpTrustReportModel) -> str:
    sections = [
        ("Inventory summary", report.inventory_summary),
        ("Auth and OAuth posture", report.auth_oauth_summary),
        ("Descriptor risk", report.descriptor_risk_summary),
        ("Drift and rug-pull risk", report.drift_risk_summary),
        ("Permission and data-flow risk", report.permission_risk_summary),
        ("Attestation", report.attestation_summary),
        ("Policy decision", report.policy_summary),
        ("MCP-BOM", report.bom_summary),
        ("Proof", report.proof_summary),
    ]
    html_text = "\n".join([
        "<!doctype html>",
        "<html><head><meta charset='utf-8'><title>MCP Trust Report</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.5}"
        "section{border:1px solid #ddd;border-radius:12px;padding:1rem;margin:1rem 0}"
        "code{background:#f6f8fa;padding:.1rem .25rem;border-radius:4px}</style>",
        "</head><body>",
        "<h1>MCP Trust Report</h1>",
        f"<p><strong>Status:</strong> <code>{html.escape(report.report_status)}</code></p>",
        f"<p>{html.escape(report.executive_summary)}</p>",
        *[
            "<section><h2>"
            + html.escape(title)
            + "</h2><pre>"
            + html.escape(json.dumps(data, indent=2, sort_keys=True))
            + "</pre></section>"
            for title, data in sections
        ],
        "<section><h2>Next actions</h2><ul>",
        *[f"<li>{html.escape(action)}</li>" for action in report.next_actions],
        "</ul></section>",
        "<section><h2>Limitations</h2><ul>",
        *[f"<li>{html.escape(item)}</li>" for item in report.limitations],
        "</ul></section>",
        "</body></html>",
    ])
    assert_mcp_public_artifact(html_text, source="mcp-trust-report.html")
    return html_text


def build_pr_comment(repo_root: Path) -> str:
    report = build_report_model(repo_root)
    permission_risk = report.permission_risk_summary.get("permission_risk_bucket", "unknown")
    descriptor_risk = report.descriptor_risk_summary.get("descriptor_risk_bucket", "unknown")
    lines = [
        "## MCP Trust Summary",
        "",
        f"- Status: `{report.report_status}`",
        f"- Policy decision: `{report.policy_summary.get('policy_decision', 'unknown')}`",
        f"- Proof status: `{report.proof_summary.get('proof_status', 'unknown')}`",
        f"- Permission risk: `{permission_risk}`",
        f"- Descriptor risk: `{descriptor_risk}`",
        "",
        "### Next actions",
        "",
        *[f"- {action}" for action in report.next_actions],
        "",
        "_Source-free: hashes, buckets, categories, and reason codes only._",
        "",
    ]
    text = "\n".join(lines)
    assert_mcp_public_artifact(text, source="mcp-trust-pr-comment.md")
    return text


def build_check_artifact(repo_root: Path) -> McpTrustCheckArtifact:
    report = build_report_model(repo_root)
    policy_decision = str(report.policy_summary.get("policy_decision", "unknown"))
    proof_status = str(report.proof_summary.get("proof_status", "unknown"))
    conclusion = _check_conclusion(policy_decision, proof_status, report.missing_artifacts)
    artifact = McpTrustCheckArtifact(
        generated_at=_now(),
        label=report.label,
        conclusion=conclusion,
        policy_decision=policy_decision,
        proof_status=proof_status,
        summary=report.executive_summary,
        action_items=report.next_actions,
        artifact_hash="pending",
        reason_codes=["MCP_REPORT_READY"],
    )
    data = artifact.to_public_dict()
    data["artifact_hash"] = _artifact_hash(data)
    return validate_check_mapping(cast("Mapping[object, object]", data))


def validate_report_mapping(payload: Mapping[object, object]) -> McpTrustReportModel:
    assert_mcp_public_artifact(dict(payload), source="mcp-trust-report.json")
    try:
        artifact = McpTrustReportModel.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP Trust report model: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP Trust report model: artifact_hash mismatch")
    return artifact


def validate_check_mapping(payload: Mapping[object, object]) -> McpTrustCheckArtifact:
    assert_mcp_public_artifact(dict(payload), source="mcp-trust-check.json")
    try:
        artifact = McpTrustCheckArtifact.model_validate(dict(payload))
    except ValidationError as error:
        raise ValueError(f"invalid MCP Trust check artifact: {error}") from error
    if artifact.artifact_hash != _artifact_hash(artifact.to_public_dict()):
        raise ValueError("invalid MCP Trust check artifact: artifact_hash mismatch")
    return artifact


def _load_summary_artifacts(repo_root: Path) -> tuple[dict[str, Mapping[str, object]], list[str]]:
    artifacts: dict[str, Mapping[str, object]] = {}
    missing: list[str] = []
    for key, name in SUMMARY_ARTIFACTS.items():
        payload = load_latest(repo_root, name)
        if not isinstance(payload, Mapping):
            missing.append(key)
            continue
        mapped = {
            str(item_key): item_value
            for item_key, item_value in cast("Mapping[object, object]", payload).items()
        }
        assert_mcp_public_artifact(mapped, source=name)
        artifacts[key] = mapped
    return artifacts, sorted(missing)


def _executive_summary(policy_decision: str, proof_status: str, missing: list[str]) -> str:
    if missing:
        return "MCP Trust evidence is partial; collect missing source-free artifacts before gating."
    if policy_decision == "mcp_trusted" and proof_status == "mcp_proof_valid":
        return "MCP Trust evidence is complete, low risk, and signed proof verification is valid."
    if policy_decision in {"mcp_block", "mcp_invalid"}:
        return "MCP Trust evidence indicates the tool surface should be blocked for review."
    if policy_decision == "mcp_requires_approval":
        return "MCP Trust evidence requires an explicit approval before agent tool use."
    return "MCP Trust evidence is available with review warnings."


def _next_actions(policy_decision: str, proof_status: str, missing: list[str]) -> list[str]:
    actions: list[str] = []
    if missing:
        actions.append("Generate missing source-free MCP Trust artifacts.")
    if policy_decision in {"mcp_block", "mcp_invalid"}:
        actions.append("Block agent access until risk findings are resolved.")
    elif policy_decision == "mcp_requires_approval":
        actions.append("Request explicit approval for risky MCP/tool usage.")
    elif policy_decision == "mcp_warn":
        actions.append("Review warning buckets before broad agent rollout.")
    else:
        actions.append("Keep monitoring descriptor drift and permission expansion.")
    if proof_status != "mcp_proof_valid":
        actions.append("Regenerate and verify the MCP Trust proof.")
    return actions


def _check_conclusion(
    policy_decision: str,
    proof_status: str,
    missing: list[str],
) -> Literal["success", "failure", "neutral", "action_required"]:
    if missing or proof_status != "mcp_proof_valid":
        return "neutral"
    if policy_decision in {"mcp_block", "mcp_invalid"}:
        return "failure"
    if policy_decision == "mcp_requires_approval":
        return "action_required"
    return "success"


def _label(artifacts: Mapping[str, Mapping[str, object]]) -> str:
    for artifact in artifacts.values():
        value = artifact.get("label")
        if isinstance(value, str):
            return value
    return "mcp_trust"


def _string(
    artifact: Mapping[str, object] | None,
    key: str,
    *,
    default: str | None = None,
) -> str | None:
    if artifact is None:
        return default
    value = artifact.get(key)
    return str(value) if isinstance(value, str) else default


def _list(artifact: Mapping[str, object] | None, key: str) -> list[str]:
    if artifact is None:
        return []
    value = artifact.get(key)
    if not isinstance(value, list):
        return []
    return [str(item) for item in cast("list[object]", value)]


def _mapping(artifact: Mapping[str, object] | None, key: str) -> dict[str, object]:
    if artifact is None:
        return {}
    value = artifact.get(key)
    if not isinstance(value, Mapping):
        return {}
    return {
        str(item_key): item_value
        for item_key, item_value in cast("Mapping[object, object]", value).items()
    }


def _markdown_dict(payload: Mapping[str, object]) -> str:
    return "\n".join(f"- `{key}`: `{value}`" for key, value in payload.items())


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _artifact_hash(payload: Mapping[str, object]) -> str:
    data = dict(payload)
    data["artifact_hash"] = ""
    return hash_obj(data)
