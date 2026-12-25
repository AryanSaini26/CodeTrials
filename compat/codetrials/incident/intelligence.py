"""Aggregate-only incident inputs for the Intelligence Network."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path

from codetrials.incident.attribution import IncidentAttribution
from codetrials.incident.failure import IncidentFailureClassification
from codetrials.incident.followups import IncidentFollowups
from codetrials.incident.impact import IncidentImpact
from codetrials.incident.linkage import IncidentReleaseLinkResult
from codetrials.incident.model import IncidentSignal
from codetrials.incident.recovery import IncidentRecoveryPlan
from codetrials.intelligence.advisories import Advisory, sign_advisory
from codetrials.intelligence.packs import Pack, sign_pack

INCIDENT_INTELLIGENCE_FIELDS: tuple[str, ...] = (
    "incident_category_bucket",
    "failure_mode_bucket",
    "agent_category_bucket",
    "release_risk_bucket",
    "attribution_confidence_bucket",
    "blast_radius_bucket",
    "monitor_category_bucket",
    "recovery_option_bucket",
    "time_to_detection_bucket",
    "time_to_recovery_bucket",
    "policy_gap_bucket",
    "validation_gap_bucket",
    "followup_category_bucket",
)

INCIDENT_INTELLIGENCE_PACK_ID = "ai-change-regression-2026-07"

_FORBIDDEN_MARKERS: tuple[str, ...] = (
    "/",
    "\\",
    "raw",
    "log",
    "stack",
    "trace",
    "customer",
    "fixture://",
    "ctinc_",
    "release_",
)


class IncidentIntelligenceError(ValueError):
    """Raised when incident intelligence data would not be aggregate-only."""


def incident_contribution_buckets(
    repo_root: Path,
    incident_id: str = "latest",
) -> dict[str, str]:
    """Build aggregate-only buckets from managed incident artifacts."""
    from codetrials.incident.store import (
        load_attribution,
        load_failure_classification,
        load_followups,
        load_impact,
        load_incident_signal,
        load_recovery_plan,
        load_recovery_verification,
        load_release_linkage,
    )

    signal = load_incident_signal(repo_root, incident_id)
    classification = _optional(lambda: load_failure_classification(repo_root, incident_id))
    attribution = _optional(lambda: load_attribution(repo_root, incident_id))
    impact = _optional(lambda: load_impact(repo_root, incident_id))
    linkage = _optional(lambda: load_release_linkage(repo_root, incident_id))
    plan = _optional(lambda: load_recovery_plan(repo_root, incident_id))
    verification = _optional(lambda: load_recovery_verification(repo_root, incident_id))
    followups = _optional(lambda: load_followups(repo_root, incident_id))

    buckets = incident_buckets_from_artifacts(
        signal,
        classification=classification,
        attribution=attribution,
        impact=impact,
        linkage=linkage,
        plan=plan,
        recovery_status=getattr(verification, "status", None),
        followups=followups,
    )
    assert_incident_buckets_safe(buckets)
    return buckets


def incident_buckets_from_artifacts(
    signal: IncidentSignal,
    *,
    classification: IncidentFailureClassification | None = None,
    attribution: IncidentAttribution | None = None,
    impact: IncidentImpact | None = None,
    linkage: IncidentReleaseLinkResult | None = None,
    plan: IncidentRecoveryPlan | None = None,
    recovery_status: str | None = None,
    followups: IncidentFollowups | None = None,
) -> dict[str, str]:
    categories = tuple(signal.signal_categories)
    failure_categories = classification.categories if classification is not None else ()
    buckets = {
        "incident_category_bucket": _first_or_multi(categories),
        "failure_mode_bucket": (
            classification.primary_category if classification is not None else "unknown"
        ),
        "agent_category_bucket": _agent_bucket(attribution),
        "release_risk_bucket": linkage.status if linkage is not None else "unknown",
        "attribution_confidence_bucket": (
            attribution.confidence if attribution is not None else "unknown"
        ),
        "blast_radius_bucket": impact.service_category if impact is not None else "unknown",
        "monitor_category_bucket": _monitor_bucket(failure_categories),
        "recovery_option_bucket": plan.recommended_option if plan is not None else "unknown",
        "time_to_detection_bucket": _duration_between(signal.started_at, signal.detected_at),
        "time_to_recovery_bucket": _recovery_bucket(signal, recovery_status),
        "policy_gap_bucket": _presence_bucket(failure_categories, {"release_gate_gap"}),
        "validation_gap_bucket": _presence_bucket(
            failure_categories,
            {"validation_gap", "test_gap"},
        ),
        "followup_category_bucket": _followup_bucket(followups),
    }
    return {key: _safe_bucket(value) for key, value in buckets.items()}


def assert_incident_buckets_safe(payload: Mapping[str, str]) -> None:
    keys = set(payload)
    expected = set(INCIDENT_INTELLIGENCE_FIELDS)
    if keys != expected:
        missing = ", ".join(sorted(expected - keys)) or "none"
        extra = ", ".join(sorted(keys - expected)) or "none"
        raise IncidentIntelligenceError(
            f"incident bucket fields mismatch; missing={missing}; extra={extra}"
        )
    for key, value in payload.items():
        if not value:
            raise IncidentIntelligenceError(f"{key} must be a non-empty string bucket")
        lowered = value.lower()
        if any(marker in lowered for marker in _FORBIDDEN_MARKERS):
            raise IncidentIntelligenceError(f"{key} contains non-aggregate data")


def build_incident_advisories(repo_root: Path, incident_id: str = "latest") -> list[Advisory]:
    buckets = incident_contribution_buckets(repo_root, incident_id)
    return [incident_advisory_from_buckets(buckets)]


def incident_advisory_from_buckets(buckets: Mapping[str, str]) -> Advisory:
    assert_incident_buckets_safe(buckets)
    severity = _advisory_severity(buckets)
    confidence = _confidence(buckets)
    advisory = Advisory(
        id="CTI-INC-2026-001",
        title="AI change incident regression pattern",
        severity=severity,
        confidence=confidence,
        affected_agent_categories=(buckets["agent_category_bucket"],),
        affected_task_categories=("incident_recovery",),
        affected_languages=(),
        recommended_policy_rules=(
            "block-ai-change-regression",
            "require-incident-recovery-verification",
        ),
        recommended_probe_packs=("ai-change-regression",),
        recommended_attack_packs=(),
        observation_count_bucket="1-10",
        first_seen="2026-07",
        trend="stable",
        privacy_note="aggregate-only incident buckets; no telemetry, logs, paths, or identifiers",
    )
    return sign_advisory(advisory)


def build_incident_policy_packs(advisories: list[Advisory]) -> list[Pack]:
    incident_ids = tuple(
        advisory.id for advisory in advisories if advisory.id.startswith("CTI-INC-")
    )
    if not incident_ids:
        return []
    pack = Pack(
        pack_id=INCIDENT_INTELLIGENCE_PACK_ID,
        version="1.0.0",
        type="incident_policy_pack",
        requires_codetrials=">=1.7.0",
        advisory_ids=incident_ids,
        contents={
            "policy.yaml": (
                "rules:\n"
                "  - id: block-ai-change-regression\n"
                "    action: require_approval\n"
                "  - id: require-incident-recovery-verification\n"
                "    action: block_until_verified\n"
            ),
            "probes.yaml": "probes:\n  - pack: ai-change-regression\n",
            "README.md": (
                "# AI change incident regression pack\n\n"
                "Derived from aggregate incident intelligence buckets only.\n"
                "Contains no telemetry, logs, paths, source, or customer data.\n"
            ),
        },
    )
    return [sign_pack(pack)]


def incident_preview_payload(repo_root: Path, incident_id: str = "latest") -> dict[str, object]:
    buckets = incident_contribution_buckets(repo_root, incident_id)
    return {
        "schema_version": "1.0",
        "kind": "incident",
        "privacy": "aggregate_buckets_only",
        "fields": dict(buckets),
    }


def _optional[T](call: Callable[[], T]) -> T | None:
    try:
        return call()
    except (OSError, ValueError):
        return None


def _first_or_multi(values: tuple[str, ...]) -> str:
    value_list = list(values)
    if not value_list:
        return "unknown"
    if len(value_list) > 1:
        return "multi_signal"
    return value_list[0]


def _agent_bucket(attribution: IncidentAttribution | None) -> str:
    if attribution is None:
        return "unknown_agent"
    if attribution.classification in {"likely", "confirmed_by_fixture", "possible"}:
        return "ai_change_associated"
    if attribution.classification == "unlikely":
        return "ai_change_unlikely"
    return "unknown_agent"


def _monitor_bucket(categories: tuple[str, ...]) -> str:
    if "missing_monitor" in categories:
        return "monitor_missing"
    if "observability_gap" in categories:
        return "observability_gap"
    return "monitor_observed"


def _presence_bucket(categories: tuple[str, ...], markers: set[str]) -> str:
    matched = sorted(set(categories).intersection(markers))
    if not matched:
        return "none_observed"
    if len(matched) > 1:
        return "multiple_gaps"
    return matched[0]


def _followup_bucket(followups: IncidentFollowups | None) -> str:
    if followups is None or not followups.tasks:
        return "none_observed"
    categories = sorted({task.category for task in followups.tasks})
    if len(categories) > 1:
        return "multiple_followups"
    return categories[0]


def _duration_between(start: str, end: str) -> str:
    try:
        start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        return "unknown"
    minutes = max(0.0, (end_dt - start_dt).total_seconds() / 60.0)
    if minutes < 5:
        return "under_5m"
    if minutes < 30:
        return "under_30m"
    if minutes < 120:
        return "under_2h"
    return "over_2h"


def _recovery_bucket(signal: IncidentSignal, recovery_status: str | None) -> str:
    if recovery_status in {"verified", "not_verified", "unknown"}:
        return f"recovery_{recovery_status}"
    if signal.resolved_at:
        return _duration_between(signal.started_at, signal.resolved_at)
    if signal.status in {"open", "investigating"}:
        return "not_recovered"
    return "unknown"


def _safe_bucket(value: str) -> str:
    normalized = value.lower().strip().replace("-", "_").replace(" ", "_")
    return "".join(ch for ch in normalized if ch.isalnum() or ch == "_") or "unknown"


def _advisory_severity(buckets: Mapping[str, str]) -> str:
    failure = buckets["failure_mode_bucket"]
    if failure in {"security_regression", "data_migration_regression", "payment_regression"}:
        return "high"
    if buckets["attribution_confidence_bucket"] in {"high", "confirmed_by_fixture"}:
        return "high"
    return "medium"


def _confidence(buckets: Mapping[str, str]) -> str:
    confidence = buckets["attribution_confidence_bucket"]
    if confidence in {"high", "confirmed_by_fixture"}:
        return "high"
    if confidence in {"medium", "low"}:
        return confidence
    return "low"


def incident_buckets_to_json(buckets: Mapping[str, str]) -> str:
    assert_incident_buckets_safe(buckets)
    return json.dumps(dict(buckets), indent=2, sort_keys=True) + "\n"
