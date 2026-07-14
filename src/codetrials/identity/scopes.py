"""Source-free scope risk analysis (Phase 8).

Analyzes an authorization envelope for overbroad, secret-adjacent, or unbounded scope risks. Emits
scope-risk categories and a worst-risk bucket — never raw tool names, MCP server names, repo names,
scopes text, or secrets. Purely derived from the envelope's scope buckets.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj
from codetrials.identity.reasons import risk_rank, worst_risk_bucket

SCHEMA_VERSION = "1.0"

_OVERBROAD_SCOPES = ("broad", "admin_like")
_SECRET_ADJACENT = ("broad", "admin_like")

# scope field -> (risk category, risk bucket when overbroad)
_SCOPE_RULES: tuple[tuple[str, str, str], ...] = (
    ("tool_scope_bucket", "overbroad_tool_scope", "high"),
    ("mcp_scope_bucket", "overbroad_mcp_scope", "high"),
    ("github_scope_bucket", "overbroad_github_scope", "high"),
    ("ci_scope_bucket", "overbroad_ci_scope", "medium"),
    ("credential_scope_bucket", "overbroad_credential_scope", "critical"),
)


def analyze_scope(envelope: object) -> dict[str, object]:
    """Analyze an authorization envelope for source-free scope risks."""
    data = cast("dict[str, object]", envelope) if isinstance(envelope, dict) else {}
    findings: list[dict[str, object]] = []
    buckets: list[str] = []
    for field, category, base in _SCOPE_RULES:
        value = str(data.get(field, "unknown"))
        if value in _OVERBROAD_SCOPES:
            bucket = base if value == "admin_like" else (
                "high" if base == "critical" else base)
            findings.append({"category": category, "risk_bucket": bucket})
            buckets.append(bucket)

    # Write access without review boundary.
    github = str(data.get("github_scope_bucket", "unknown"))
    ci = str(data.get("ci_scope_bucket", "unknown"))
    if github in ("write_limited", *_OVERBROAD_SCOPES) or ci in _OVERBROAD_SCOPES:
        findings.append({"category": "write_access_without_review", "risk_bucket": "medium"})
        buckets.append("medium")

    # Secret-adjacent credential scope.
    if str(data.get("credential_scope_bucket", "unknown")) in _SECRET_ADJACENT:
        findings.append({"category": "secret_adjacent_scope", "risk_bucket": "high"})
        buckets.append("high")

    # Unbounded time window is a network/boundary risk multiplier.
    if str(data.get("time_window_bucket", "unknown")) == "unbounded":
        findings.append({"category": "network_access_without_boundary", "risk_bucket": "high"})
        buckets.append("high")

    worst = worst_risk_bucket(tuple(buckets), default="low")
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "finding_count": len(findings),
        "findings": sorted(findings, key=lambda f: -risk_rank(str(f["risk_bucket"]))),
        "worst_risk_bucket": worst,
        "state": "identity_warn" if worst in ("low", "medium") else "identity_requires_approval",
        "reason_code": "IDENTITY_SCOPE_RISK_READY",
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return result


def explain_scope(analysis: object) -> str:
    if not isinstance(analysis, dict):
        return "Scope risk: unknown."
    data = cast("dict[str, object]", analysis)
    cats = ", ".join(
        str(f.get("category")) for f in cast("list[dict[str, object]]", data.get("findings", []))
    ) or "none"
    return (
        f"Scope risk: {data.get('finding_count', 0)} finding(s), worst "
        f"{data.get('worst_risk_bucket', 'low')} [{cats}]. "
        "Risk categories and buckets only — no tool, MCP, repo names, or scope text."
    )
