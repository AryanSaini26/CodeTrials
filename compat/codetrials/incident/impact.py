"""Privacy-safe incident severity and impact buckets."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.incident.failure import IncidentFailureClassification
from codetrials.incident.model import IncidentSignal

IMPACT_DIMENSIONS: tuple[str, ...] = (
    "user_visible",
    "duration_bucket",
    "service_category",
    "route_category",
    "error_rate_bucket",
    "latency_bucket",
    "security_impact_bucket",
    "data_impact_bucket",
    "revenue_impact_bucket",
    "compliance_impact_bucket",
    "customer_impact_bucket",
)

_SEVERITY_BUCKETS: dict[str, str] = {
    "low": "low",
    "medium": "medium",
    "high": "high",
    "critical": "critical",
}

_ROUTE_CATEGORIES: tuple[str, ...] = (
    "payment",
    "auth",
    "checkout",
    "api",
    "dependency",
    "configuration",
    "unknown",
)


class IncidentImpactError(ValueError):
    """Raised when impact cannot be built or loaded."""


@dataclass(frozen=True, slots=True)
class IncidentImpact:
    impact_id: str
    incident_id: str
    severity_bucket: str
    user_visible: str
    duration_bucket: str
    service_category: str
    route_category: str
    error_rate_bucket: str
    latency_bucket: str
    security_impact_bucket: str
    data_impact_bucket: str
    revenue_impact_bucket: str
    compliance_impact_bucket: str
    customer_impact_bucket: str
    reason_codes: tuple[str, ...]
    evidence_hashes: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "impact_id": self.impact_id,
            "incident_id": self.incident_id,
            "severity_bucket": self.severity_bucket,
            "user_visible": self.user_visible,
            "duration_bucket": self.duration_bucket,
            "service_category": self.service_category,
            "route_category": self.route_category,
            "error_rate_bucket": self.error_rate_bucket,
            "latency_bucket": self.latency_bucket,
            "security_impact_bucket": self.security_impact_bucket,
            "data_impact_bucket": self.data_impact_bucket,
            "revenue_impact_bucket": self.revenue_impact_bucket,
            "compliance_impact_bucket": self.compliance_impact_bucket,
            "customer_impact_bucket": self.customer_impact_bucket,
            "reason_codes": list(self.reason_codes),
            "evidence_hashes": list(self.evidence_hashes),
            "limitations": list(self.limitations),
        }


def build_incident_impact(
    signal: IncidentSignal,
    *,
    classification: IncidentFailureClassification | None = None,
) -> IncidentImpact:
    severity = _SEVERITY_BUCKETS.get(signal.severity, "unknown")
    categories = set(classification.categories if classification is not None else ())
    categories.add(classification.primary_category if classification is not None else "unknown")
    signal_categories = set(signal.signal_categories)
    services = tuple(_safe_category(value) for value in signal.affected_service_categories)
    service_category = next((value for value in services if value != "unknown"), "unknown")
    route_category = _route_category(services, signal_categories, categories)

    reason_codes: list[str] = [f"INCIDENT_SEVERITY_{signal.severity.upper()}"]
    if signal.status in {"open", "investigating"}:
        reason_codes.append("INCIDENT_UNRESOLVED")
    if classification is None:
        reason_codes.append("FAILURE_CLASSIFICATION_MISSING")
    else:
        reason_codes.append(f"FAILURE_MODE_{classification.primary_category.upper()}")

    return IncidentImpact(
        impact_id=f"ctimpact_{_hash_json(signal.to_dict())[:16]}",
        incident_id=signal.incident_id,
        severity_bucket=severity,
        user_visible=_user_visible(signal),
        duration_bucket=_duration_bucket(signal),
        service_category=service_category,
        route_category=route_category,
        error_rate_bucket=_metric_bucket(
            severity,
            signal_categories,
            {"error_rate", "payment_failure_rate", "auth_failure_rate"},
        ),
        latency_bucket=_metric_bucket(severity, signal_categories, {"latency"}),
        security_impact_bucket=_security_bucket(severity, categories, signal_categories),
        data_impact_bucket="unknown" if severity == "critical" else "none_observed",
        revenue_impact_bucket=_revenue_bucket(severity, route_category, categories),
        compliance_impact_bucket=_compliance_bucket(severity, categories),
        customer_impact_bucket=_customer_bucket(signal),
        reason_codes=tuple(dict.fromkeys(reason_codes)),
        evidence_hashes=tuple(_evidence_hashes(signal, classification)),
        limitations=(
            "Impact is estimated from sanitized incident metadata and buckets only.",
            "No customer, payment, trace, log, path, repository, or private "
            "telemetry data is stored.",
        ),
    )


def impact_to_json(impact: IncidentImpact) -> str:
    return json.dumps(impact.to_dict(), indent=2, sort_keys=True) + "\n"


def load_impact_file(path: Path) -> IncidentImpact:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentImpactError(f"incident impact not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentImpactError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    return IncidentImpact(
        impact_id=str(payload.get("impact_id", "")),
        incident_id=str(payload.get("incident_id", "")),
        severity_bucket=str(payload.get("severity_bucket", "unknown")),
        user_visible=str(payload.get("user_visible", "unknown")),
        duration_bucket=str(payload.get("duration_bucket", "unknown")),
        service_category=str(payload.get("service_category", "unknown")),
        route_category=str(payload.get("route_category", "unknown")),
        error_rate_bucket=str(payload.get("error_rate_bucket", "none_observed")),
        latency_bucket=str(payload.get("latency_bucket", "none_observed")),
        security_impact_bucket=str(payload.get("security_impact_bucket", "none_observed")),
        data_impact_bucket=str(payload.get("data_impact_bucket", "none_observed")),
        revenue_impact_bucket=str(payload.get("revenue_impact_bucket", "none_observed")),
        compliance_impact_bucket=str(payload.get("compliance_impact_bucket", "none_observed")),
        customer_impact_bucket=str(payload.get("customer_impact_bucket", "unknown")),
        reason_codes=tuple(_strings(payload, "reason_codes")),
        evidence_hashes=tuple(_strings(payload, "evidence_hashes")),
        limitations=tuple(_strings(payload, "limitations")),
    )


def explain_impact(impact: IncidentImpact) -> str:
    lines = [
        "# Incident impact",
        "",
        f"Incident: {impact.incident_id}",
        f"Severity bucket: {impact.severity_bucket}",
    ]
    for dimension in IMPACT_DIMENSIONS:
        lines.append(f"- {dimension}: {getattr(impact, dimension)}")
    lines.append(f"Reason codes: {', '.join(impact.reason_codes) or 'none'}")
    return "\n".join(lines) + "\n"


def _user_visible(signal: IncidentSignal) -> str:
    if signal.status == "unknown":
        return "unknown"
    if signal.severity in {"medium", "high", "critical"}:
        return "yes"
    if signal.status == "resolved":
        return "limited"
    return "unknown"


def _duration_bucket(signal: IncidentSignal) -> str:
    started = _parse_time(signal.started_at)
    end_source = signal.resolved_at or signal.detected_at
    ended = _parse_time(end_source)
    if started is None or ended is None:
        return "unknown"
    minutes = max(0.0, (ended - started).total_seconds() / 60)
    if signal.resolved_at is None and signal.status in {"open", "investigating", "unknown"}:
        return "unresolved"
    if minutes <= 15:
        return "0_15m"
    if minutes <= 60:
        return "15m_1h"
    if minutes <= 4 * 60:
        return "1h_4h"
    if minutes <= 24 * 60:
        return "4h_24h"
    return "over_24h"


def _route_category(
    services: tuple[str, ...],
    signal_categories: set[str],
    categories: set[str],
) -> str:
    if "payment_failure_rate" in signal_categories or "payment_regression" in categories:
        return "payment"
    if "auth_failure_rate" in signal_categories or "auth_regression" in categories:
        return "auth"
    for value in services:
        if value in _ROUTE_CATEGORIES:
            return value
    return "unknown"


def _metric_bucket(severity: str, signal_categories: set[str], relevant: set[str]) -> str:
    if not signal_categories.intersection(relevant):
        return "none_observed"
    return severity if severity in {"low", "medium", "high", "critical"} else "unknown"


def _security_bucket(
    severity: str,
    categories: set[str],
    signal_categories: set[str],
) -> str:
    if "security_regression" in categories:
        return severity
    if "auth_failure_rate" in signal_categories:
        return "high" if severity == "critical" else severity
    return "none_observed"


def _revenue_bucket(severity: str, route_category: str, categories: set[str]) -> str:
    if route_category == "payment" or "payment_regression" in categories:
        return severity
    return "none_observed"


def _compliance_bucket(severity: str, categories: set[str]) -> str:
    if "security_regression" in categories:
        return severity
    return "none_observed"


def _customer_bucket(signal: IncidentSignal) -> str:
    if signal.status == "unknown":
        return "unknown"
    return _SEVERITY_BUCKETS.get(signal.severity, "unknown")


def _safe_category(value: str) -> str:
    normalized = value.strip().lower().replace("_", "-")
    if normalized in {"payments", "payment", "checkout", "auth", "api", "dependency"}:
        return "payment" if normalized == "payments" else normalized
    if normalized in {"configuration", "config"}:
        return "configuration"
    return "unknown"


def _parse_time(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _evidence_hashes(
    signal: IncidentSignal,
    classification: IncidentFailureClassification | None,
) -> list[str]:
    hashes = [f"sha256:{_hash_json(signal.to_dict())}"]
    if classification is not None:
        hashes.append(f"sha256:{_hash_json(classification.to_dict())}")
        hashes.extend(classification.evidence_hashes)
    return list(dict.fromkeys(hashes))


def _strings(payload: Mapping[str, object], key: str) -> list[str]:
    value = payload.get(key)
    if isinstance(value, list):
        return [str(item) for item in cast(list[object], value)]
    if isinstance(value, str):
        return [value]
    return []


def _hash_json(payload: object) -> str:
    import hashlib

    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
