"""Contract profiles and objective templates (Trial 008).

Profiles are source-free templates (not compliance claims) that produce a proposed contract with a
curated set of measurable objectives. Every objective maps to an existing CodeTrials evidence
adapter and evaluator — no new detector is introduced. Scope is expressed as buckets and counts.
"""

from __future__ import annotations

from typing import cast

from codetrials.contracts.common import hash_obj
from codetrials.contracts.reasons import CONTRACT_PROFILES

# Objective templates: (id, category, evidence_source, evaluation, freshness_days, window_days).
OBJECTIVE_TEMPLATES: dict[str, tuple[str, str, str, int, int]] = {
    "CT-AUTH-001": ("agent_authorization", "identity", "critical_authorization_valid", 7, 3),
    "CT-DELEG-001": ("delegation_validity", "identity", "delegation_valid", 7, 3),
    "CT-MCP-001": ("mcp_trust", "mcp_trust", "high_risk_tools_governed", 7, 7),
    "CT-MCP-002": ("mcp_permission", "mcp_trust", "mcp_permission_posture_ok", 7, 7),
    "CT-MCP-003": ("tool_descriptor_drift", "mcp_trust", "no_tool_descriptor_drift", 7, 7),
    "CT-CHANGE-001": ("agentic_change", "change", "critical_changes_proven", 7, 3),
    "CT-SCAN-001": ("scanner_evidence", "trust", "scanner_evidence_present", 14, 7),
    "CT-EXPO-001": ("exposure_path", "exposure", "no_critical_unblocked_paths", 7, 7),
    "CT-CTRL-001": ("control_validation", "control_tower", "controls_passing", 7, 7),
    "CT-FRESH-001": ("evidence_freshness", "control_tower", "evidence_fresh", 7, 3),
    "CT-PROOF-001": ("proof_validity", "control_tower", "proofs_valid", 7, 3),
    "CT-REMED-001": ("remediation_timeliness", "control_tower", "remediation_on_time", 7, 3),
    "CT-EXC-001": ("exception_expiry", "control_tower", "no_expired_exceptions", 7, 3),
    "CT-LIVE-001": ("live_coverage", "live", "live_github_ci_covered", 7, 7),
    "CT-ROUTE-001": ("evidence_routing", "evidence_router", "routing_ready", 7, 7),
    "CT-INCID-001": ("incident_response", "adr", "incident_response_ready", 14, 7),
    "CT-PRIV-001": ("privacy_validation", "control_tower", "privacy_guard_passing", 7, 3),
    "CT-SLO-001": ("policy_slo", "control_tower", "policy_slos_met", 7, 7),
    "CT-REVIEW-001": ("finding_review", "assessment", "high_severity_findings_reviewed", 14, 7),
    "CT-SCOPE-001": ("assessment_scope", "assessment", "assessment_scope_covered", 30, 14),
}

_PROFILE_OBJECTIVES: dict[str, tuple[str, ...]] = {
    "github-only": ("CT-AUTH-001", "CT-CHANGE-001", "CT-LIVE-001", "CT-CTRL-001", "CT-PROOF-001"),
    "github-mcp-ci": (
        "CT-AUTH-001", "CT-MCP-001", "CT-MCP-002", "CT-CHANGE-001", "CT-LIVE-001", "CT-EXPO-001",
        "CT-CTRL-001", "CT-FRESH-001", "CT-PROOF-001"),
    "continuous-assurance": tuple(OBJECTIVE_TEMPLATES),
    "assessment-conversion": (
        "CT-AUTH-001", "CT-MCP-001", "CT-CHANGE-001", "CT-EXPO-001", "CT-CTRL-001", "CT-PROOF-001",
        "CT-REVIEW-001", "CT-SCOPE-001"),
    "security-sensitive": (
        "CT-AUTH-001", "CT-DELEG-001", "CT-MCP-001", "CT-MCP-002", "CT-MCP-003", "CT-CHANGE-001",
        "CT-EXPO-001", "CT-CTRL-001", "CT-PROOF-001", "CT-INCID-001", "CT-PRIV-001"),
    "regulated-fintech-readiness": tuple(OBJECTIVE_TEMPLATES),
    "startup": ("CT-AUTH-001", "CT-MCP-001", "CT-CHANGE-001", "CT-CTRL-001", "CT-PROOF-001"),
    "enterprise": tuple(OBJECTIVE_TEMPLATES),
}

_PROFILE_SURFACES: dict[str, tuple[str, ...]] = {
    "github-only": ("github",),
    "github-mcp-ci": ("github", "mcp", "ci"),
    "startup": ("github", "mcp"),
}


def list_profiles() -> list[str]:
    return list(CONTRACT_PROFILES)


def profile_objectives(profile: str) -> tuple[str, ...]:
    return _PROFILE_OBJECTIVES.get(profile, _PROFILE_OBJECTIVES["continuous-assurance"])


def build_objective(objective_id: str) -> dict[str, object] | None:
    template = OBJECTIVE_TEMPLATES.get(objective_id)
    if template is None:
        return None
    category, source, evaluation, freshness, window = template
    return {
        "id": objective_id,
        "category": category,
        "description": f"Assurance objective for {category} via {source} evidence.",
        "evidence_source": source,
        "evaluation": evaluation,
        "frequency": "weekly",
        "evidence_max_age_days": freshness,
        "target": "met",
        "remediation_window_days": window,
    }


def build_contract(
    profile: str,
    *,
    surfaces: tuple[str, ...] | None = None,
    start: str = "2026-08-01",
    end: str = "2027-07-31",
    label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free proposed contract for a profile."""
    profile = profile if profile in CONTRACT_PROFILES else "continuous-assurance"
    objective_ids = profile_objectives(profile)
    objectives = [o for o in (build_objective(oid) for oid in objective_ids) if o is not None]
    resolved_surfaces = surfaces or _PROFILE_SURFACES.get(
        profile, ("github", "mcp", "ci", "identity", "exposure"))
    contract: dict[str, object] = {
        "version": "1.0",
        "profile": profile,
        "label": label,
        "term": {
            "start": start,
            "end": end,
            "review_frequency": "monthly",
            "executive_review_frequency": "quarterly",
        },
        "scope": {
            "repository_count_bucket": "1-5",
            "team_count_bucket": "1",
            "agent_count_bucket": "1-3",
            "surfaces": list(resolved_surfaces),
        },
        "objectives": objectives,
    }
    contract["contract_id"] = hash_obj(contract)
    return contract


def show_profile(profile: str) -> dict[str, object] | None:
    if profile not in CONTRACT_PROFILES:
        return None
    objective_ids = profile_objectives(profile)
    return {
        "profile": profile,
        "objective_count": len(objective_ids),
        "objective_ids": list(objective_ids),
        "surfaces": list(_PROFILE_SURFACES.get(profile, ("github", "mcp", "ci"))),
        "note": "template only; not a compliance claim",
    }


def render_contract_yaml(contract: object) -> str:
    """Render a contract dict as YAML (source-free)."""
    import yaml

    data = cast("dict[str, object]", contract) if isinstance(contract, dict) else {}
    return yaml.safe_dump(data, sort_keys=False)
