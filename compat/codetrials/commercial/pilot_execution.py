"""v4.4.1 continuous-assurance pilot execution scaffolding."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset

BASELINE_CHECKS: tuple[str, ...] = (
    "valid_identity",
    "valid_authority",
    "valid_passport",
    "fresh_evidence",
    "local_policy_admit",
    "short_lived_permit",
    "protected_action_success",
    "signed_decision_receipt",
)

DEGRADATION_SCENARIOS: tuple[str, ...] = (
    "evidence_stale",
    "assurance_objective_at_risk",
    "assurance_objective_breached",
    "delegated_authority_narrows",
    "passport_revoked",
    "issuer_key_compromised",
)

ENFORCEMENT_SCENARIOS: tuple[str, ...] = (
    "permit_re_evaluation",
    "permit_revocation",
    "replay_refusal",
    "sensitive_action_approval",
    "wrong_resource_refusal",
    "recovery_after_valid_remediation",
)

MONITORING_METRICS: tuple[str, ...] = (
    "event_delivery_success_bucket",
    "verification_success_bucket",
    "decision_latency_bucket",
    "revocation_propagation_bucket",
    "false_positive_review_bucket",
    "human_approval_frequency_bucket",
    "support_hours_bucket",
    "operational_incident_bucket",
    "recovery_success_bucket",
)

FACT_TYPES: tuple[str, ...] = (
    "observed_fact",
    "customer_supplied_fact",
    "fixture_result",
    "target",
    "hypothesis",
    "unknown",
    "limitation",
)


def trusted_baseline_template() -> dict[str, object]:
    """Return the trusted baseline demonstration checklist."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "checks": {check: False for check in BASELINE_CHECKS},
        "output": "signed_decision_receipt",
        "private_storage": ".codetrials/commercial/private/pilot-observations/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="trusted-baseline-template.json")
    return payload


def evaluate_trusted_baseline(payload: Mapping[str, object]) -> dict[str, object]:
    """Evaluate a source-free trusted baseline checklist."""

    data = dict(payload)
    assert_commercial_public_asset(data, source="trusted-baseline-input.json")
    checks_raw = data.get("checks")
    if not isinstance(checks_raw, Mapping):
        raise ValueError("trusted baseline requires checks")
    checks = _bool_map(cast("Mapping[object, object]", checks_raw), BASELINE_CHECKS)
    missing = [key for key, value in checks.items() if not value]
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "baseline": "trusted_baseline",
        "checks": checks,
        "passed": not missing,
        "missing": missing,
        "state": "baseline_established" if not missing else "baseline_incomplete",
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="trusted-baseline-result.json")
    return result


def degradation_scenario_plan() -> dict[str, object]:
    """Return the required degradation scenario plan."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "scenarios": list(DEGRADATION_SCENARIOS),
        "expected_enterprise_behaviors": [
            "policy_re_evaluation",
            "permit_restriction_or_revocation",
            "signed_response_receipt",
            "executive_evidence_entry",
        ],
        "live_actions_performed": False,
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="degradation-scenario-plan.json")
    return payload


def enforcement_scenario_plan() -> dict[str, object]:
    """Return the required enforcement scenario plan."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "scenarios": list(ENFORCEMENT_SCENARIOS),
        "expected_outputs": [
            "decision_receipt",
            "revoked_or_restricted_permit",
            "replay_refusal_evidence",
            "approval_evidence",
            "recovery_evidence",
        ],
        "live_actions_performed": False,
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="enforcement-scenario-plan.json")
    return payload


def monitoring_period_template() -> dict[str, object]:
    """Return the fourteen-to-thirty-day monitoring period template."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "recommended_duration_days": [14, 30],
        "metrics": {metric: "unknown" for metric in MONITORING_METRICS},
        "private_storage": ".codetrials/commercial/private/pilot-observations/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="monitoring-period-template.json")
    return payload


def evaluate_monitoring_period(payload: Mapping[str, object]) -> dict[str, object]:
    """Evaluate source-free monitoring-period metric buckets."""

    data = dict(payload)
    assert_commercial_public_asset(data, source="monitoring-period-input.json")
    metrics_raw = data.get("metrics")
    if not isinstance(metrics_raw, Mapping):
        raise ValueError("monitoring period requires metrics")
    metrics = _string_map(cast("Mapping[object, object]", metrics_raw), MONITORING_METRICS)
    unknown = [key for key, value in metrics.items() if value == "unknown"]
    issue = [
        key for key, value in metrics.items()
        if value in ("blocked", "missed_target", "high", "incident")
    ]
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "metrics": metrics,
        "unknown_count": len(unknown),
        "issue_count": len(issue),
        "state": "monitoring_evidence_ready" if not unknown else "monitoring_incomplete",
        "issues": issue,
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="monitoring-period-result.json")
    return result


def weekly_pilot_report_template() -> dict[str, object]:
    """Return the weekly pilot report template with explicit fact typing."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-000",
        "week_index": 1,
        "allowed_fact_types": list(FACT_TYPES),
        "sections": [
            {"name": "what_was_tested", "fact_type": "unknown", "summary_bucket": "unknown"},
            {"name": "what_passed", "fact_type": "unknown", "summary_bucket": "unknown"},
            {"name": "what_failed", "fact_type": "unknown", "summary_bucket": "unknown"},
            {"name": "what_was_blocked", "fact_type": "unknown", "summary_bucket": "unknown"},
            {"name": "approval_activity", "fact_type": "unknown", "summary_bucket": "unknown"},
            {"name": "remaining_risks", "fact_type": "unknown", "summary_bucket": "unknown"},
            {"name": "limitations", "fact_type": "limitation", "summary_bucket": "unknown"},
        ],
        "private_storage": ".codetrials/commercial/private/pilot-observations/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="weekly-pilot-report-template.json")
    return payload


def validate_weekly_pilot_report(payload: Mapping[str, object]) -> dict[str, object]:
    """Validate fact typing for a weekly pilot report."""

    data = dict(payload)
    assert_commercial_public_asset(data, source="weekly-pilot-report-input.json")
    sections_raw = data.get("sections")
    if not isinstance(sections_raw, Sequence) or isinstance(sections_raw, (str, bytes)):
        raise ValueError("weekly pilot report requires sections")
    invalid: list[str] = []
    sections = cast("Sequence[object]", sections_raw)
    for index, section in enumerate(sections):
        if not isinstance(section, Mapping):
            invalid.append(f"section_{index}_not_mapping")
            continue
        fact_type = str(cast("Mapping[object, object]", section).get("fact_type", "unknown"))
        if fact_type not in FACT_TYPES:
            invalid.append(f"section_{index}_invalid_fact_type")
    result: dict[str, object] = {
        "schema_version": "4.4.1",
        "valid": not invalid,
        "invalid": invalid,
        "section_count": len(sections),
        "state": "weekly_report_valid" if not invalid else "weekly_report_invalid",
        "label": "local_demo",
    }
    assert_commercial_public_asset(result, source="weekly-pilot-report-validation.json")
    return result


def executive_readout_template() -> dict[str, object]:
    """Return the executive readout template for Ticket 055."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "sections": [
            "what was tested",
            "what passed",
            "what failed",
            "what CodeTrials blocked",
            "what required approval",
            "remaining risks",
            "integration effort",
            "operational effort",
            "production recommendation",
            "annual proposal",
        ],
        "fact_type_required": True,
        "legal_review_required_before_external_use": True,
        "private_storage": ".codetrials/commercial/private/pilot-observations/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="executive-readout-template.json")
    return payload


def phase10_summary() -> dict[str, object]:
    """Return a source-free Phase 10 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "continuous_assurance_pilot_execution",
        "mixed_tickets": ["050", "051", "052", "053", "055"],
        "code_tickets": ["054"],
        "assets": [
            "trusted baseline checklist",
            "degradation scenario plan",
            "enforcement scenario plan",
            "monitoring period template",
            "weekly pilot report template",
            "executive readout template",
        ],
        "live_actions_performed": False,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase10-summary.json")
    return summary


def write_pilot_execution_pack(out_dir: Path) -> Path:
    """Write Phase 10 continuous-assurance pilot execution assets."""

    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, object] = {
        "trusted-baseline-template.json": trusted_baseline_template(),
        "degradation-scenario-plan.json": degradation_scenario_plan(),
        "enforcement-scenario-plan.json": enforcement_scenario_plan(),
        "monitoring-period-template.json": monitoring_period_template(),
        "weekly-pilot-report-template.json": weekly_pilot_report_template(),
        "executive-readout-template.json": executive_readout_template(),
        "phase10-summary.json": phase10_summary(),
    }
    for name, payload in artifacts.items():
        _write_json(out_dir / name, payload)
    return out_dir


def load_pilot_execution_payload(path: Path) -> dict[str, object]:
    """Load a source-free pilot execution JSON object."""

    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read pilot execution JSON: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError("pilot execution JSON must be an object")
    return cast("dict[str, object]", payload)


def _bool_map(raw: Mapping[object, object], required_keys: tuple[str, ...]) -> dict[str, bool]:
    result: dict[str, bool] = {}
    for key in required_keys:
        value = raw.get(key)
        if not isinstance(value, bool):
            raise ValueError(f"{key} must be true or false")
        result[key] = value
    return result


def _string_map(raw: Mapping[object, object], required_keys: tuple[str, ...]) -> dict[str, str]:
    result: dict[str, str] = {}
    for key in required_keys:
        value = raw.get(key, "unknown")
        if not isinstance(value, str):
            raise ValueError(f"{key} must be a string bucket")
        result[key] = value
    return result


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
