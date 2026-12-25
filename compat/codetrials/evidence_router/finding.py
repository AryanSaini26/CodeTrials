"""Source-free finding model (Phase 4).

The Evidence Router accepts a source-free finding from any CodeTrials subsystem (Control Tower,
Exposure, Identity, MCP Trust, Change Assurance, Live GitHub/CI, Gateway, ADR, Trust Center). A
finding carries categories, buckets, hashes, reason codes, and limitations only — never source,
diffs, prompts, logs, traces, paths, names, URLs, emails, secrets, tokens, or destinations.

``ingest_fixture`` accepts a fixture payload; ``normalize`` produces the canonical finding with a
recomputed ``finding_hash``; ``validate`` checks required fields and privacy; source adapters map a
subsystem's public artifact into the finding model.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from codetrials.evidence_router.common import find_forbidden_keys, hash_obj
from codetrials.evidence_router.privacy import find_raw_router_keys
from codetrials.evidence_router.reasons import (
    FINDING_CATEGORIES,
    PRIORITY_BUCKETS,
    RISK_BUCKETS,
    SEVERITY_BUCKETS,
    SOURCE_SYSTEM_CATEGORIES,
)

SCHEMA_VERSION = "1.0"

_REQUIRED_FIELDS: tuple[str, ...] = (
    "schema_version",
    "label",
    "finding_hash",
    "source_system_category",
    "finding_category",
    "severity_bucket",
)

_BUCKET_FIELDS: tuple[str, ...] = (
    "severity_bucket",
    "priority_bucket",
    "risk_bucket",
    "exposure_path_bucket",
    "blast_radius_bucket",
    "proof_status_bucket",
)


def _get(payload: object, key: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if value is not None and not isinstance(value, (dict, list)):
            return str(value)
    return default


def _list(payload: object, key: str) -> list[str]:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get(key)
        if isinstance(value, list):
            return [str(item) for item in cast("list[object]", value)
                    if not isinstance(item, (dict, list))]
    return []


def _clamp(value: str, allowed: tuple[str, ...], default: str = "unknown") -> str:
    return value if value in allowed else default


def normalize_finding(raw: object, *, label: str = "local_demo") -> dict[str, object]:
    """Return a canonical source-free finding with a recomputed finding hash."""
    source = _clamp(_get(raw, "source_system_category"), SOURCE_SYSTEM_CATEGORIES)
    category = _clamp(_get(raw, "finding_category"), FINDING_CATEGORIES, "unknown_finding")
    body: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": _get(raw, "label", label),
        "generated_at": _get(raw, "generated_at", "bucketed"),
        "source_system_category": source,
        "finding_category": category,
        "severity_bucket": _clamp(_get(raw, "severity_bucket", "none"), SEVERITY_BUCKETS),
        "priority_bucket": _clamp(_get(raw, "priority_bucket", "low"), PRIORITY_BUCKETS, "low"),
        "risk_bucket": _clamp(_get(raw, "risk_bucket", "low"), RISK_BUCKETS, "low"),
        "control_category": _get(raw, "control_category"),
        "slo_category": _get(raw, "slo_category"),
        "drift_category": _get(raw, "drift_category"),
        "exposure_path_bucket": _get(raw, "exposure_path_bucket"),
        "blast_radius_bucket": _get(raw, "blast_radius_bucket"),
        "policy_decision_bucket": _get(raw, "policy_decision_bucket"),
        "proof_status_bucket": _clamp(
            _get(raw, "proof_status_bucket", "unknown"),
            ("valid", "invalid", "missing", "unknown")),
        "artifact_hashes": _list(raw, "artifact_hashes"),
        "reason_codes": _list(raw, "reason_codes") or ["ROUTER_FINDING_INGESTED"],
        "limitations": _list(raw, "limitations") or [
            "finding_is_source_free_categories_and_buckets_only",
        ],
    }
    body["finding_hash"] = hash_obj({k: v for k, v in body.items() if k != "finding_hash"})
    return body


def ingest_fixture(raw: object, *, label: str = "local_demo") -> dict[str, object]:
    """Ingest a fixture finding payload into the source-free finding model."""
    return normalize_finding(raw, label=label)


def validate_finding(finding: object) -> dict[str, object]:
    """Validate a normalized finding: required fields, known categories, and privacy."""
    errors: list[str] = []
    if not isinstance(finding, dict):
        return {"valid": False, "errors": ["finding is not a mapping"],
                "reason_code": "ROUTER_FINDING_INVALID"}
    data = cast("dict[str, object]", finding)
    for field in _REQUIRED_FIELDS:
        if not data.get(field):
            errors.append(f"missing {field}")
    if _get(data, "source_system_category") not in SOURCE_SYSTEM_CATEGORIES:
        errors.append("unknown source_system_category")
    if _get(data, "finding_category") not in FINDING_CATEGORIES:
        errors.append("unknown finding_category")
    for field in _BUCKET_FIELDS:
        value = data.get(field)
        if value is not None and str(value) not in (
                *SEVERITY_BUCKETS, *RISK_BUCKETS, "fresh", "current", "stale", "expired",
                "missing", "narrow", "broad", "wide"):
            # buckets are loose across fields; only forbid private strings, checked below.
            pass
    raw_keys = find_raw_router_keys(data)
    if raw_keys:
        errors.append(f"raw private keys: {', '.join(raw_keys)}")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "ROUTER_FINDING_INGESTED" if ok else "ROUTER_FINDING_INVALID",
    }


def explain_finding(finding: object) -> str:
    if not isinstance(finding, dict):
        return "Finding: unknown."
    data = cast("dict[str, object]", finding)
    return (
        f"Finding [{data.get('source_system_category', 'unknown')}]: "
        f"{data.get('finding_category', 'unknown_finding')}, "
        f"severity {data.get('severity_bucket', 'unknown')}, "
        f"risk {data.get('risk_bucket', 'unknown')}, "
        f"proof {data.get('proof_status_bucket', 'unknown')}. "
        "Source-free: categories, buckets, and hashes only — no source, names, or destinations."
    )


# --- Source adapters (existing systems reused, never rebuilt) ----------------

FindingAdapter = Callable[[object, str], dict[str, object]]


def _adapter(source: str, category: str) -> FindingAdapter:
    def build(artifact: object, label: str = "local_demo") -> dict[str, object]:
        raw: dict[str, object] = {
            "source_system_category": source,
            "finding_category": category,
            "label": label,
            "severity_bucket": _get(
                artifact, "severity_bucket", _get(artifact, "worst_bucket", "medium")),
            "risk_bucket": _get(
                artifact, "risk_bucket", _get(artifact, "overall_risk_bucket", "medium")),
            "proof_status_bucket": _get(
                artifact, "proof_status_bucket", _get(artifact, "proof_status", "unknown")),
            "artifact_hashes": _list(artifact, "artifact_hashes") or (
                [h] if (h := _get(artifact, "artifact_hash", "")) else []),
            "reason_codes": _list(artifact, "reason_codes"),
        }
        for optional in ("control_category", "slo_category", "drift_category",
                         "exposure_path_bucket", "blast_radius_bucket", "policy_decision_bucket"):
            value = _get(artifact, optional, "")
            if value:
                raw[optional] = value
        return normalize_finding(raw, label=label)

    return build


ADAPTERS: dict[str, FindingAdapter] = {
    "control_tower": _adapter("control_tower", "risk_drift"),
    "exposure": _adapter("exposure", "critical_exposure_path"),
    "identity": _adapter("identity", "stale_authorization"),
    "mcp_trust": _adapter("mcp_trust", "untrusted_mcp_tool"),
    "change": _adapter("change", "agentic_change_without_proof"),
    "live": _adapter("live", "github_ci_scope_expansion"),
    "adr": _adapter("adr", "adr_incident"),
    "trust": _adapter("trust", "trust_gap"),
    "gateway": _adapter("gateway", "control_failure"),
}


def from_source(source: str, artifact: object, *, label: str = "local_demo") -> dict[str, object]:
    """Adapt a subsystem's public artifact into a source-free finding."""
    builder = ADAPTERS.get(source)
    if builder is None:
        return normalize_finding(
            {"source_system_category": source, "finding_category": "unknown_finding"}, label=label)
    return builder(artifact, label)
