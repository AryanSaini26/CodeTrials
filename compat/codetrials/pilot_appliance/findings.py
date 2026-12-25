"""Assessment finding collection (Phase 12).

Collects findings across the platform (Control Tower, Exposure, Identity, MCP Trust, Change, Live,
Gateway/ADR/Trust, Evidence Router) into one assessment finding list, deduplicated by hash and
category, with a priority bucket assigned. Findings carry categories, buckets, hashes, reason codes,
and limitations only — never source, names, URLs, or identities.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj
from codetrials.pilot_appliance.reasons import (
    FINDING_CATEGORIES,
    REMEDIATION_CATEGORIES,
    RISK_BUCKETS,
    SEVERITY_BUCKETS,
    count_bucket,
    risk_rank,
)

SCHEMA_VERSION = "1.0"

# Per-module: the finding category and default severity for a source-derived finding.
_MODULE_FINDING: dict[str, tuple[str, str]] = {
    "control_tower": ("control_failure", "high"),
    "exposure": ("critical_exposure_path", "critical"),
    "identity": ("stale_authorization", "high"),
    "mcp_trust": ("untrusted_mcp_tool", "high"),
    "change": ("agentic_change_without_proof", "high"),
    "live": ("github_ci_scope_expansion", "medium"),
    "evidence_router": ("proof_failure", "critical"),
}

_REMEDIATION_FOR: dict[str, str] = {
    "control_failure": "tighten_gateway_policy",
    "critical_exposure_path": "reduce_agent_scope",
    "stale_authorization": "expire_stale_authorization",
    "untrusted_mcp_tool": "remove_untrusted_tool",
    "agentic_change_without_proof": "require_proof_before_merge",
    "github_ci_scope_expansion": "require_github_check",
    "proof_failure": "require_proof_before_merge",
    "trust_gap": "refresh_trust_evidence",
    "adr_incident": "enable_adr_rule",
}


def _clamp(value: str, allowed: tuple[str, ...], default: str) -> str:
    return value if value in allowed else default


def _priority_for(severity: str, risk: str, proof_status: str) -> str:
    rank = max(risk_rank(severity), risk_rank(risk))
    if proof_status == "invalid":
        rank = max(rank, risk_rank("critical"))
    return {0: "low", 1: "low", 2: "medium", 3: "high", 4: "critical"}.get(rank, "low")


def normalize_finding(raw: object, *, label: str = "local_demo") -> dict[str, object]:
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    source = str(data.get("source_system_category", "unknown"))
    category = _clamp(
        str(data.get("finding_category", "unknown_finding")), FINDING_CATEGORIES, "unknown_finding")
    severity = _clamp(str(data.get("severity_bucket", "medium")), SEVERITY_BUCKETS, "medium")
    risk = _clamp(str(data.get("risk_bucket", severity)), RISK_BUCKETS, "medium")
    proof_status = str(data.get("proof_status_bucket", "unknown"))
    remediation = str(data.get("remediation_category", _REMEDIATION_FOR.get(category, "unknown")))
    finding: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "source_system_category": source,
        "finding_category": category,
        "risk_bucket": risk,
        "severity_bucket": severity,
        "priority_bucket": _priority_for(severity, risk, proof_status),
        "affected_surface_bucket": str(data.get("affected_surface_bucket", source)),
        "evidence_hashes": [str(h) for h in cast(
            "list[object]", data.get("evidence_hashes", [])) if not isinstance(h, (dict, list))],
        "proof_status_bucket": proof_status,
        "remediation_category": (
            remediation if remediation in REMEDIATION_CATEGORIES else "unknown"),
        "owner_category": str(data.get("owner_category", "security_team")),
        "limitations": ["finding_is_source_free_categories_and_buckets_only"],
        "reason_codes": ["ASSESSMENT_FINDINGS_READY"],
    }
    finding["finding_hash"] = hash_obj(
        {k: v for k, v in finding.items() if k != "finding_hash"})
    return finding


def _derive_from_run(run: object) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    if not isinstance(run, dict):
        return findings
    modules = cast("list[object]", cast("dict[str, object]", run).get("modules", []))
    for module in modules:
        if not isinstance(module, dict):
            continue
        m = cast("dict[str, object]", module)
        if m.get("run_status_bucket") != "ran":
            continue
        category, severity = _MODULE_FINDING.get(str(m.get("module_category")), ("", ""))
        if not category:
            continue
        proof_status = str(m.get("proof_status_bucket", "unknown"))
        findings.append(normalize_finding({
            "source_system_category": str(m.get("module_category")),
            "finding_category": ("proof_failure" if proof_status == "invalid" else category),
            "severity_bucket": ("critical" if proof_status == "invalid" else severity),
            "proof_status_bucket": proof_status,
        }))
    return findings


def collect_findings(
    repo_root: Path,
    *,
    run: object = None,
    extra: list[object] | None = None,
    label: str = "local_demo",
) -> dict[str, object]:
    """Collect and dedupe assessment findings from the run and any extra source-free findings."""
    raw_findings = _derive_from_run(run)
    for item in extra or []:
        raw_findings.append(normalize_finding(item, label=label))

    seen: set[str] = set()
    deduped: list[dict[str, object]] = []
    for finding in raw_findings:
        key = f"{finding['source_system_category']}:{finding['finding_category']}"
        fhash = str(finding["finding_hash"])
        if fhash in seen or key in seen:
            continue
        seen.add(fhash)
        seen.add(key)
        deduped.append(finding)

    critical = sum(1 for f in deduped if f["severity_bucket"] == "critical")
    top = max((str(f["priority_bucket"]) for f in deduped), key=risk_rank, default="none")
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "finding_count": len(deduped),
        "finding_count_bucket": count_bucket(len(deduped)),
        "critical_finding_count_bucket": count_bucket(critical),
        "top_priority_bucket": top if deduped else "none",
        "findings": deduped,
        "reason_codes": (
            ["ASSESSMENT_FINDINGS_READY"] if deduped else ["ASSESSMENT_FINDINGS_EMPTY"]),
        "limitations": [
            "findings_deduped_by_hash_and_source_category",
            "priority_buckets_only_no_private_data",
        ],
    }
    result["findings_hash"] = hash_obj({k: v for k, v in result.items() if k != "findings_hash"})
    if find_forbidden_keys(result):
        result["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return result


def validate_findings(findings: object) -> dict[str, object]:
    errors: list[str] = []
    if not isinstance(findings, dict):
        return {"valid": False, "errors": ["findings is not a mapping"],
                "reason_code": "ASSESSMENT_FINDINGS_READY"}
    data = cast("dict[str, object]", findings)
    if "findings" not in data:
        errors.append("missing findings")
    if not data.get("findings_hash"):
        errors.append("missing findings_hash")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok, "errors": errors,
        "reason_code": "PILOT_PRIVACY_VIOLATION" if forbidden else "ASSESSMENT_FINDINGS_READY"}


def explain_findings(findings: object) -> str:
    if not isinstance(findings, dict):
        return "Findings: unknown."
    data = cast("dict[str, object]", findings)
    return (
        f"Findings: {data.get('finding_count', 0)} collected "
        f"(top priority {data.get('top_priority_bucket', 'none')}, "
        f"critical bucket {data.get('critical_finding_count_bucket', 'none')}). "
        "Deduped, source-free buckets only."
    )
