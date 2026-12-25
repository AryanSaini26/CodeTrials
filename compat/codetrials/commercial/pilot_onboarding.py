"""v4.4.1 pilot provisioning and onboarding wrapper.

This composes the existing Pilot Appliance and Assessment stores into the commercial proof sprint.
It creates source-free plans and evidence-status artifacts only; it never starts containers,
connects to live services, or stores real customer data.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.pilot_appliance.compose import (
    compose_validation_record,
    env_template,
    env_validation_record,
    generate_compose,
)
from codetrials.pilot_appliance.config import default_config as default_appliance_config
from codetrials.pilot_appliance.connect import build_connection_doctor, build_connection_plan
from codetrials.pilot_appliance.health import build_health
from codetrials.pilot_appliance.scope import default_scope
from codetrials.pilot_appliance.store import ASSESSMENT_STORE, PILOT_STORE

ONBOARDING_CHECKS: tuple[str, ...] = (
    "signing_readiness",
    "passport_readiness",
    "trust_bundle",
    "relying_party_policy",
    "signal_transmitter",
    "signal_receiver",
    "mcp_or_github_adapter",
    "clock_synchronization",
    "replay_ledger",
    "revocation",
    "storage",
    "privacy",
    "verifier",
    "reports",
)

VENDOR_METRICS: tuple[str, ...] = (
    "time_to_first_valid_passport_bucket",
    "time_to_first_signed_event_bucket",
    "integration_change_bucket",
    "documentation_gap_bucket",
    "support_hours_bucket",
    "conformance_failure_bucket",
)

ENTERPRISE_METRICS: tuple[str, ...] = (
    "time_to_trust_bundle_bucket",
    "policy_setup_bucket",
    "identity_integration_bucket",
    "protected_workflow_setup_bucket",
    "security_question_bucket",
    "operator_training_bucket",
    "support_hours_bucket",
)


def provision_bilateral_pilot(repo_root: Path, *, local: bool = True) -> dict[str, object]:
    """Generate source-free pilot appliance and assessment provisioning artifacts."""

    PILOT_STORE.init_layout(repo_root)
    ASSESSMENT_STORE.init_layout(repo_root)
    appliance_config = default_appliance_config()
    compose_text = generate_compose(local=local)
    env_text = env_template()
    assessment_scope = default_scope()
    health = build_health(repo_root)
    connection_plan = build_connection_plan(repo_root, assessment_scope)
    connection_doctor = build_connection_doctor(repo_root, assessment_scope)

    PILOT_STORE.save_latest(repo_root, "pilot-appliance-config.yaml", appliance_config)
    PILOT_STORE.save_latest(repo_root, "compose-validation.json", compose_validation_record(
        compose_text))
    PILOT_STORE.save_latest(repo_root, "env-validation.json", env_validation_record(env_text))
    PILOT_STORE.save_latest(repo_root, "pilot-health.json", health)
    ASSESSMENT_STORE.save_latest(repo_root, "assessment-scope.yaml", assessment_scope)
    ASSESSMENT_STORE.save_latest(repo_root, "connection-plan.json", connection_plan)
    ASSESSMENT_STORE.save_latest(repo_root, "connection-doctor.json", connection_doctor)

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "profile": "bilateral_continuous_assurance",
        "state": "pilot_provisioning_ready",
        "local_only": local,
        "artifacts": {
            "pilot_store": ".codetrials/pilot-appliance/latest/",
            "assessment_store": ".codetrials/assessment/latest/",
            "pilot_appliance_config": "pilot-appliance-config.yaml",
            "compose_validation": "compose-validation.json",
            "env_validation": "env-validation.json",
            "pilot_health": "pilot-health.json",
            "assessment_scope": "assessment-scope.yaml",
            "connection_plan": "connection-plan.json",
            "connection_doctor": "connection-doctor.json",
        },
        "generated_capabilities": [
            "vendor environment",
            "enterprise environment",
            "separate signing identity plan",
            "separate storage plan",
            "public trust-material exchange plan",
            "trust bundle setup checkpoint",
            "relying-party policy setup checkpoint",
            "signal stream setup checkpoint",
            "health checks",
            "teardown reference",
        ],
        "live_actions_performed": False,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="pilot-provisioning-summary.json")
    PILOT_STORE.save_latest(repo_root, "pilot-readiness.json", summary)
    return summary


def onboarding_doctor(repo_root: Path) -> dict[str, object]:
    """Run a source-free v4.4.1 pilot onboarding doctor."""

    pilot_health = build_health(repo_root)
    connection_doctor = build_connection_doctor(repo_root, default_scope())
    checks: list[dict[str, str]] = []
    blocking = 0
    for check in ONBOARDING_CHECKS:
        status = _onboarding_status(check, pilot_health, connection_doctor)
        if status == "blocking":
            blocking += 1
        checks.append({"name": check, "status": status})
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "state": "onboarding_ready" if blocking == 0 else "onboarding_blocked",
        "blocking_count": blocking,
        "checks": checks,
        "pilot_health_state": str(pilot_health.get("state", "unknown")),
        "connection_state": str(connection_doctor.get("state", "unknown")),
        "privacy": "status buckets only; no customer data, connector details, or secrets",
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="pilot-onboarding-doctor.json")
    return result


def vendor_onboarding_template() -> dict[str, object]:
    """Return the vendor onboarding measurement template for Ticket 048."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "side": "vendor",
        "target_hypothesis": "two_business_days_or_less",
        "metrics": {metric: "unknown" for metric in VENDOR_METRICS},
        "private_storage": ".codetrials/commercial/private/pilot-observations/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="vendor-onboarding-template.json")
    return payload


def enterprise_onboarding_template() -> dict[str, object]:
    """Return the enterprise onboarding measurement template for Ticket 049."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "side": "enterprise",
        "target_hypothesis": "five_business_days_or_less",
        "metrics": {metric: "unknown" for metric in ENTERPRISE_METRICS},
        "private_storage": ".codetrials/commercial/private/pilot-observations/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="enterprise-onboarding-template.json")
    return payload


def evaluate_onboarding_measurement(payload: Mapping[str, object]) -> dict[str, object]:
    """Evaluate a source-free vendor or enterprise onboarding measurement."""

    source_free_payload = dict(payload)
    assert_commercial_public_asset(source_free_payload, source="onboarding-measurement-input.json")
    side = _string_field(source_free_payload, "side", default="vendor")
    if side not in ("vendor", "enterprise"):
        raise ValueError("side must be vendor or enterprise")
    required = VENDOR_METRICS if side == "vendor" else ENTERPRISE_METRICS
    metrics_raw = source_free_payload.get("metrics")
    if not isinstance(metrics_raw, Mapping):
        raise ValueError("onboarding measurement requires metrics")
    metrics = _string_map(cast("Mapping[object, object]", metrics_raw), required)
    unknown = [key for key, value in metrics.items() if value == "unknown"]
    blocked = [
        key for key, value in metrics.items()
        if value in ("blocked", "missed_target", "high_support")
    ]
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": _string_field(
            source_free_payload, "anonymous_pair_id", default="anon-pair-000"),
        "side": side,
        "metrics": metrics,
        "unknown_count": len(unknown),
        "blocked_count": len(blocked),
        "state": "onboarding_measurement_ready" if not unknown and not blocked
        else "onboarding_measurement_incomplete",
        "missing_or_blocked": unknown + blocked,
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="onboarding-measurement-result.json")
    return result


def phase9_summary() -> dict[str, object]:
    """Return a source-free Phase 9 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "pilot_provisioning_and_onboarding",
        "code_tickets": ["046", "047"],
        "mixed_tickets": ["048", "049"],
        "assets": [
            "bilateral pilot provisioning wrapper",
            "onboarding doctor",
            "vendor onboarding measurement template",
            "enterprise onboarding measurement template",
        ],
        "live_actions_performed": False,
        "customer_specific_work_not_started_by_code": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase9-summary.json")
    return summary


def write_pilot_onboarding_pack(out_dir: Path) -> Path:
    """Write Phase 9 pilot provisioning and onboarding templates."""

    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, object] = {
        "vendor-onboarding-template.json": vendor_onboarding_template(),
        "enterprise-onboarding-template.json": enterprise_onboarding_template(),
        "phase9-summary.json": phase9_summary(),
    }
    for name, payload in artifacts.items():
        _write_json(out_dir / name, payload)
    return out_dir


def load_onboarding_payload(path: Path) -> dict[str, object]:
    """Load a source-free onboarding JSON object."""

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read onboarding JSON: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError("onboarding JSON must be an object")
    return cast("dict[str, object]", payload)


def _onboarding_status(
    check: str, pilot_health: Mapping[str, object], connection_doctor: Mapping[str, object]
) -> str:
    if check in {"signing_readiness", "storage", "privacy", "verifier", "reports"}:
        return "ready" if pilot_health.get("state") == "pilot_ready" else "blocking"
    if check in {
        "passport_readiness",
        "trust_bundle",
        "relying_party_policy",
        "signal_transmitter",
        "signal_receiver",
        "mcp_or_github_adapter",
        "replay_ledger",
        "revocation",
    }:
        return "ready" if connection_doctor.get("state") == "assessment_ready" else "blocking"
    return "advisory"


def _string_map(raw: Mapping[object, object], required_keys: tuple[str, ...]) -> dict[str, str]:
    result: dict[str, str] = {}
    for key in required_keys:
        value = raw.get(key, "unknown")
        if not isinstance(value, str):
            raise ValueError(f"{key} must be a string bucket")
        result[key] = value
    return result


def _string_field(payload: Mapping[str, object], key: str, *, default: str) -> str:
    value = payload.get(key, default)
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string")
    return value


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
