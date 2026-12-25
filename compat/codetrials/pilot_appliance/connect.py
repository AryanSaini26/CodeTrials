"""Connection plan and connector doctor (Phase 10).

Source-free connection planning for evidence sources (GitHub App/Actions, scanner evidence, MCP
inventory, agent identity, Control Tower, Exposure, Trust Center, ADR, Gateway, Evidence Router).
Missing optional connectors are warnings; missing required connectors block the assessment. Plans
carry connection status buckets and env-variable names only — never URLs, repo names, identities,
tokens, or secrets.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj
from codetrials.pilot_appliance.reasons import (
    EVIDENCE_SOURCE_CATEGORIES,
    REQUIRED_CONNECTORS,
)

SCHEMA_VERSION = "1.0"

# Per-connector: the CodeTrials area whose latest proof/artifact indicates it is wired.
_CONNECTOR_AREA: dict[str, str] = {
    "github_app": "live",
    "github_actions": "live",
    "scanner_evidence": "change",
    "mcp_inventory": "mcp-trust",
    "agent_identity": "identity",
    "control_tower": "control-tower",
    "exposure": "exposure",
    "trust_center": "trust",
    "adr": "adr",
    "gateway": "gateway",
    "evidence_router": "evidence-router",
}

# Env variable names an operator wires up per connector (names only, never values).
_CONNECTOR_ENV: dict[str, tuple[str, ...]] = {
    "github_app": ("CODETRIALS_GITHUB_APP_ID", "CODETRIALS_GITHUB_PRIVATE_KEY_PATH",
                   "CODETRIALS_GITHUB_WEBHOOK_SECRET_ENV"),
    "github_actions": ("CODETRIALS_GITHUB_TOKEN_ENV",),
    "evidence_router": ("CODETRIALS_EVIDENCE_ROUTER_API_TOKEN",),
}


def _connector_present(repo_root: Path, connector: str, enabled: set[str]) -> str:
    if connector not in enabled:
        return "optional_missing" if connector not in REQUIRED_CONNECTORS else "not_configured"
    area = _CONNECTOR_AREA.get(connector, connector)
    latest = repo_root / ".codetrials" / area / "latest"
    if latest.is_dir() and any(latest.glob("*.json")):
        return "validated"
    return "configured"


def build_connection_plan(
    repo_root: Path, scope: object = None, *, label: str = "local_demo",
) -> dict[str, object]:
    """Build a source-free connection plan for the enabled evidence sources."""
    enabled = _enabled_categories(scope)
    connectors: list[dict[str, object]] = []
    blocked = 0
    warnings = 0
    for connector in EVIDENCE_SOURCE_CATEGORIES:
        status = _connector_present(repo_root, connector, enabled)
        required = connector in REQUIRED_CONNECTORS
        if required and status != "validated":
            blocked += 1
        elif status != "validated":
            warnings += 1
        connectors.append({
            "evidence_source_category": connector,
            "required": required,
            "connection_status_bucket": status,
            "required_secret_env_names": list(_CONNECTOR_ENV.get(connector, ())),
        })
    state = "assessment_blocked" if blocked else "assessment_ready"
    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "state": state,
        "connector_count": len(connectors),
        "required_missing_count": blocked,
        "optional_missing_count": warnings,
        "connectors": connectors,
        "reason_codes": (
            ["ASSESSMENT_CONNECTION_BLOCKED"] if blocked
            else ["ASSESSMENT_CONNECTION_PLAN_READY"]),
        "limitations": [
            "connection_plan_records_status_buckets_and_env_names_only",
            "no_urls_repo_names_identities_tokens_or_secrets",
        ],
    }
    plan["connection_plan_hash"] = hash_obj(
        {k: v for k, v in plan.items() if k != "connection_plan_hash"})
    if find_forbidden_keys(plan):
        plan["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return plan


def build_connection_doctor(
    repo_root: Path, scope: object = None, *, label: str = "local_demo",
) -> dict[str, object]:
    """Diagnose connectors: blocking (required missing) vs advisory (optional missing)."""
    plan = build_connection_plan(repo_root, scope, label=label)
    connectors = cast("list[dict[str, object]]", plan["connectors"])
    blocking = [c for c in connectors
                if c["required"] and c["connection_status_bucket"] != "validated"]
    advisory = [c for c in connectors
                if not c["required"] and c["connection_status_bucket"] != "validated"]
    doctor: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "state": plan["state"],
        "blocking_count": len(blocking),
        "advisory_count": len(advisory),
        "blocking_connectors": [str(c["evidence_source_category"]) for c in blocking],
        "advisory_connectors": [str(c["evidence_source_category"]) for c in advisory],
        "reason_codes": plan["reason_codes"],
        "limitations": [
            "doctor_reports_status_buckets_only_never_raw_connector_state",
        ],
    }
    if find_forbidden_keys(doctor):
        doctor["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return doctor


def validate_connection_plan(plan: object) -> dict[str, object]:
    errors: list[str] = []
    if not isinstance(plan, dict):
        return {"valid": False, "errors": ["plan is not a mapping"],
                "reason_code": "ASSESSMENT_CONNECTION_PLAN_READY"}
    data = cast("dict[str, object]", plan)
    if "connectors" not in data:
        errors.append("missing connectors")
    if not data.get("connection_plan_hash"):
        errors.append("missing connection_plan_hash")
    forbidden = find_forbidden_keys(data)
    if forbidden:
        errors.append(f"forbidden keys: {', '.join(sorted(set(forbidden)))}")
    ok = not errors
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": ("PILOT_PRIVACY_VIOLATION" if forbidden
                        else "ASSESSMENT_CONNECTION_PLAN_READY"),
    }


def explain_connection_plan(plan: object) -> str:
    if not isinstance(plan, dict):
        return "Connection plan: unknown."
    data = cast("dict[str, object]", plan)
    return (
        f"Connection plan: {data.get('state', 'unknown')} "
        f"({data.get('required_missing_count', 0)} required missing, "
        f"{data.get('optional_missing_count', 0)} optional missing). "
        "Status buckets and env-variable names only; no URLs, repo names, or identities."
    )


def _enabled_categories(scope: object) -> set[str]:
    if isinstance(scope, dict):
        enabled = cast("dict[str, object]", scope).get("source_categories_enabled")
        if isinstance(enabled, list):
            return {str(s) for s in cast("list[object]", enabled)}
    return set(EVIDENCE_SOURCE_CATEGORIES)
