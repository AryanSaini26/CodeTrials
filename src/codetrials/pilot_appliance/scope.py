"""Assessment configuration and scope (Phase 9).

A guided, source-free AI Coding Agent Security Assessment scope. Source-free mode is required;
success criteria are bucketed. The scope declares which evidence source categories are enabled and
the per-area scope buckets — categories and buckets only, never source, names, URLs, or identities.
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj
from codetrials.pilot_appliance.reasons import EVIDENCE_SOURCE_CATEGORIES

CONFIG_VERSION = "1.0"

_SCOPE_AREAS: tuple[str, ...] = (
    "github_ci_scope_bucket",
    "mcp_scope_bucket",
    "identity_scope_bucket",
    "change_scope_bucket",
    "exposure_scope_bucket",
    "control_tower_scope_bucket",
    "evidence_router_scope_bucket",
    "scanner_evidence_scope_bucket",
)

_SCOPE_BUCKETS: tuple[str, ...] = ("none", "minimal", "standard", "full", "unknown")


def default_config() -> str:
    """Return the default source-free assessment config YAML."""
    return (
        "# CodeTrials AI Coding Agent Security Assessment config\n"
        f'version: "{CONFIG_VERSION}"\n'
        "assessment_type: ai_coding_agent_security_assessment\n"
        "privacy_profile: source_free\n"
        "deployment_mode: local_self_hosted\n"
        "allow_live_connectors: false\n"
        "proof:\n"
        "  required: true\n"
    )


def default_scope() -> str:
    """Return a default source-free assessment scope YAML (standard depth across areas)."""
    lines = [
        "# CodeTrials AI Coding Agent Security Assessment scope (source-free)",
        f'version: "{CONFIG_VERSION}"',
        "assessment_type: ai_coding_agent_security_assessment",
        "deployment_mode_bucket: local_self_hosted",
        "privacy_profile: source_free",
        "source_categories_enabled:",
    ]
    lines.extend(f"  - {name}" for name in EVIDENCE_SOURCE_CATEGORIES)
    for area in _SCOPE_AREAS:
        lines.append(f"{area}: standard")
    lines.extend([
        "success_criteria_buckets:",
        "  - critical_findings_reviewed",
        "  - proof_coverage_improved",
        "  - remediation_roadmap_delivered",
    ])
    return "\n".join(lines) + "\n"


def build_scope(raw: object, *, label: str = "local_demo") -> dict[str, object]:
    """Normalize a raw scope mapping into a canonical source-free scope with a hash."""
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    enabled_raw = data.get("source_categories_enabled")
    enabled = [str(s) for s in cast("list[object]", enabled_raw)] if isinstance(
        enabled_raw, list) else list(EVIDENCE_SOURCE_CATEGORIES)
    enabled = [s for s in enabled if s in EVIDENCE_SOURCE_CATEGORIES]
    success_raw = data.get("success_criteria_buckets")
    success = [str(s) for s in cast("list[object]", success_raw)] if isinstance(
        success_raw, list) else ["critical_findings_reviewed"]
    scope: dict[str, object] = {
        "schema_version": CONFIG_VERSION,
        "label": label,
        "assessment_type": "ai_coding_agent_security_assessment",
        "deployment_mode_bucket": str(data.get("deployment_mode_bucket", "local_self_hosted")),
        "privacy_profile": str(data.get("privacy_profile", "source_free")),
        "source_categories_enabled": enabled,
    }
    for area in _SCOPE_AREAS:
        value = str(data.get(area, "standard"))
        scope[area] = value if value in _SCOPE_BUCKETS else "standard"
    scope["success_criteria_buckets"] = success
    scope["limitations"] = [
        "scope_is_source_free_categories_and_buckets_only",
        "source_free_mode_required",
    ]
    scope["reason_codes"] = ["ASSESSMENT_SCOPE_READY"]
    scope["assessment_hash"] = hash_obj(
        {k: v for k, v in scope.items() if k != "assessment_hash"})
    return scope


def validate_scope(raw: object) -> dict[str, object]:
    """Validate an assessment scope (yaml text or dict)."""
    errors: list[str] = []
    data: object
    if isinstance(raw, str):
        try:
            data = yaml.safe_load(raw)
        except yaml.YAMLError as error:
            return {"valid": False, "errors": [f"invalid yaml: {error}"],
                    "reason_code": "ASSESSMENT_SCOPE_INVALID"}
    else:
        data = raw
    if not isinstance(data, dict):
        return {"valid": False, "errors": ["scope is not a mapping"],
                "reason_code": "ASSESSMENT_SCOPE_INVALID"}
    mapping = cast("dict[str, object]", data)
    if mapping.get("assessment_type") != "ai_coding_agent_security_assessment":
        errors.append("assessment_type must be ai_coding_agent_security_assessment")
    if mapping.get("privacy_profile") not in ("source_free", "strict"):
        errors.append("privacy_profile must be source_free (or strict)")
    enabled = mapping.get("source_categories_enabled")
    if not isinstance(enabled, list) or not enabled:
        errors.append("source_categories_enabled must be a non-empty list")
    if find_forbidden_keys(mapping):
        errors.append("forbidden private fields present")
    ok = not errors
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "ASSESSMENT_SCOPE_READY" if ok else "ASSESSMENT_SCOPE_INVALID",
    }


def explain_scope(raw: object) -> str:
    scope = build_scope(raw) if isinstance(raw, dict) else build_scope(_load(raw))
    enabled = cast("list[str]", scope.get("source_categories_enabled", []))
    return (
        f"Assessment scope [{scope.get('assessment_type')}]: "
        f"{len(enabled)} evidence source categories enabled, "
        f"deployment {scope.get('deployment_mode_bucket')}, privacy "
        f"{scope.get('privacy_profile')}. Categories and buckets only; source-free."
    )


def _load(raw: object) -> object:
    if isinstance(raw, str):
        try:
            return yaml.safe_load(raw)
        except yaml.YAMLError:
            return {}
    return raw
