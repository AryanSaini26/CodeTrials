"""Public-safe incident/observability correlation adapters.

This layer correlates an incident signal with fixture-shaped observability events.
It intentionally stores only categories, buckets, reason codes, and hashes. Provider
payload bodies remain private and are reduced in memory before any public artifact
is created.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.adapters import IncidentAdapterError, ingest_incident
from codetrials.incident.model import IncidentSignal
from codetrials.release_assurance.observability import OBSERVABILITY_PROVIDERS
from codetrials.risk.secrets import scan_and_redact

INCIDENT_OBSERVABILITY_PROVIDERS: tuple[str, ...] = tuple(
    provider
    for provider in OBSERVABILITY_PROVIDERS
    if provider
    in {
        "prometheus",
        "datadog",
        "grafana",
        "sentry",
        "honeycomb",
        "new_relic",
        "github_actions",
        "custom_json",
    }
)

_PROVIDER_ADAPTERS: dict[str, str] = {
    "prometheus": "prometheus_alert",
    "datadog": "datadog_event",
    "grafana": "prometheus_alert",
    "sentry": "sentry_issue",
    "honeycomb": "custom_json",
    "new_relic": "custom_json",
    "github_actions": "github_actions_failure",
    "custom_json": "custom_json",
}


class IncidentObservabilityError(ValueError):
    """Raised when observability correlation cannot be built or loaded."""


@dataclass(frozen=True, slots=True)
class IncidentObservabilityMatch:
    provider: str
    fixture_id: str
    matched: bool
    score: int
    signal_categories: tuple[str, ...]
    service_categories: tuple[str, ...]
    telemetry_buckets: tuple[str, ...]
    reason_codes: tuple[str, ...]
    evidence_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "provider": self.provider,
            "fixture_id": self.fixture_id,
            "matched": self.matched,
            "score": self.score,
            "signal_categories": list(self.signal_categories),
            "service_categories": list(self.service_categories),
            "telemetry_buckets": list(self.telemetry_buckets),
            "reason_codes": list(self.reason_codes),
            "evidence_hash": self.evidence_hash,
        }


@dataclass(frozen=True, slots=True)
class IncidentObservabilityCorrelation:
    correlation_id: str
    incident_id: str
    status: str
    providers: tuple[str, ...]
    matches: tuple[IncidentObservabilityMatch, ...]
    reason_codes: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "correlation_id": self.correlation_id,
            "incident_id": self.incident_id,
            "status": self.status,
            "providers": list(self.providers),
            "matches": [match.to_dict() for match in self.matches],
            "reason_codes": list(self.reason_codes),
            "limitations": list(self.limitations),
        }


def correlate_observability(
    signal: IncidentSignal,
    fixtures: Mapping[str, object] | None = None,
) -> IncidentObservabilityCorrelation:
    """Correlate a sanitized incident signal against observability fixtures."""
    fixture_map = _fixture_map(signal, fixtures)
    matches = tuple(
        _correlate_provider(signal, provider, payload)
        for provider, payload in fixture_map.items()
        if provider in INCIDENT_OBSERVABILITY_PROVIDERS
    )
    if not matches:
        raise IncidentObservabilityError("no supported observability fixtures were provided")
    matched_count = sum(1 for match in matches if match.matched)
    status = "correlated" if matched_count else "not_correlated"
    if matched_count and matched_count < len(matches):
        status = "partially_correlated"
    reason_codes: list[str] = [f"OBSERVABILITY_MATCHES_{matched_count}_OF_{len(matches)}"]
    if matched_count:
        reason_codes.append("OBSERVABILITY_SIGNALS_OVERLAP")
    else:
        reason_codes.append("OBSERVABILITY_SIGNALS_DO_NOT_OVERLAP")
    return IncidentObservabilityCorrelation(
        correlation_id=f"ctobscorr_{_hash_json(signal.to_dict())[:16]}",
        incident_id=signal.incident_id,
        status=status,
        providers=tuple(match.provider for match in matches),
        matches=matches,
        reason_codes=tuple(reason_codes),
        limitations=(
            "Correlation uses fixture-normalized categories, buckets, and service classes only.",
            "Provider event bodies, stack frames, traces, and customer-specific details "
            "are not persisted.",
        ),
    )


def observability_correlation_to_json(correlation: IncidentObservabilityCorrelation) -> str:
    return json.dumps(correlation.to_dict(), indent=2, sort_keys=True) + "\n"


def load_observability_correlation_file(path: Path) -> IncidentObservabilityCorrelation:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentObservabilityError(
            f"incident observability correlation not found: {path}"
        ) from error
    except json.JSONDecodeError as error:
        raise IncidentObservabilityError(
            f"invalid incident observability correlation JSON: {path}: {error}"
        ) from error
    if not isinstance(data, dict):
        raise IncidentObservabilityError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    return observability_correlation_from_dict(payload)


def observability_correlation_from_dict(
    payload: Mapping[str, object],
) -> IncidentObservabilityCorrelation:
    raw_matches = payload.get("matches", [])
    if not isinstance(raw_matches, list):
        raise IncidentObservabilityError("matches must be a list")
    matches: list[IncidentObservabilityMatch] = []
    for item in cast(list[object], raw_matches):
        if not isinstance(item, dict):
            raise IncidentObservabilityError("matches entries must be objects")
        matches.append(_match_from_dict(cast(Mapping[str, object], item)))
    return IncidentObservabilityCorrelation(
        correlation_id=_string(payload, "correlation_id"),
        incident_id=_string(payload, "incident_id"),
        status=_string(payload, "status"),
        providers=_tuple(payload, "providers"),
        matches=tuple(matches),
        reason_codes=_tuple(payload, "reason_codes"),
        limitations=_tuple(payload, "limitations"),
    )


def explain_observability_correlation(
    correlation: IncidentObservabilityCorrelation,
) -> str:
    matched = [match for match in correlation.matches if match.matched]
    lines = [
        f"Incident observability correlation {correlation.correlation_id}",
        f"Incident: {correlation.incident_id}",
        f"Status: {correlation.status}",
        f"Matched providers: {len(matched)}/{len(correlation.matches)}",
        "",
        "Provider matches:",
    ]
    for match in correlation.matches:
        outcome = "match" if match.matched else "no match"
        reasons = ", ".join(match.reason_codes) or "none"
        lines.append(
            f"- {match.provider}: {outcome}, score {match.score}, reasons: {reasons}"
        )
    lines.extend(["", "Limitations:"])
    lines.extend(f"- {limitation}" for limitation in correlation.limitations)
    return "\n".join(lines) + "\n"


def _fixture_map(
    signal: IncidentSignal,
    fixtures: Mapping[str, object] | None,
) -> dict[str, Mapping[str, object]]:
    if fixtures is None:
        return {
            provider: _default_fixture(provider, signal)
            for provider in INCIDENT_OBSERVABILITY_PROVIDERS
        }
    normalized: dict[str, Mapping[str, object]] = {}
    for provider, payload in fixtures.items():
        provider_key = provider.replace("-", "_")
        if provider_key not in INCIDENT_OBSERVABILITY_PROVIDERS:
            continue
        if not isinstance(payload, dict):
            raise IncidentObservabilityError(f"{provider} fixture must be a JSON object")
        normalized[provider_key] = cast(Mapping[str, object], payload)
    return normalized


def _default_fixture(provider: str, signal: IncidentSignal) -> Mapping[str, object]:
    category = signal.signal_categories[0]
    service = (
        signal.affected_service_categories[0]
        if signal.affected_service_categories
        else "unknown"
    )
    common = {
        "incident_id": signal.incident_id,
        "service": service,
        "severity": signal.severity,
        "status": signal.status,
        "category": category,
        "started_at": signal.started_at,
        "detected_at": signal.detected_at,
        "metrics": [
            {
                "name": category,
                "baseline_bucket": "low",
                "current_bucket": signal.severity,
                "trend": "regressed",
            }
        ],
    }
    if provider == "prometheus":
        return {
            **common,
            "alertname": f"{category}_alert",
            "labels": {"service": service, "severity": signal.severity, "status": "firing"},
        }
    if provider == "datadog":
        return {**common, "title": f"{category} event", "source": "monitor"}
    if provider == "sentry":
        return {**common, "title": f"{category} issue", "level": signal.severity}
    if provider == "github_actions":
        return {**common, "workflow": "release-validation", "conclusion": "failure"}
    return {
        **common,
        "schema_version": "1.0",
        "source": "custom",
        "public_safe_summary": (
            f"{provider} fixture categories overlapped with incident signal."
        ),
        "affected_service_categories": [service],
        "signal_categories": [category],
        "telemetry_buckets": list(signal.telemetry_buckets),
    }


def _correlate_provider(
    signal: IncidentSignal,
    provider: str,
    payload: Mapping[str, object],
) -> IncidentObservabilityMatch:
    evidence_hash = _hash_json(_redacted_json_safe(payload))
    fixture_id = f"{provider}:{evidence_hash[:12]}"
    try:
        observed = ingest_incident(
            _PROVIDER_ADAPTERS[provider],
            _provider_payload(provider, signal, payload),
        )
    except IncidentAdapterError:
        observed = _fallback_signal(signal, provider, payload)
    signal_overlap = sorted(set(signal.signal_categories).intersection(observed.signal_categories))
    service_overlap = sorted(
        set(signal.affected_service_categories).intersection(observed.affected_service_categories)
    )
    score = 0
    reasons: list[str] = []
    if signal_overlap:
        score += 60
        reasons.append("SIGNAL_CATEGORY_OVERLAP")
    if service_overlap:
        score += 25
        reasons.append("SERVICE_CATEGORY_OVERLAP")
    if observed.severity == signal.severity:
        score += 10
        reasons.append("SEVERITY_BUCKET_MATCH")
    if observed.status == signal.status:
        score += 5
        reasons.append("STATUS_BUCKET_MATCH")
    matched = score >= 60
    if not matched:
        reasons.append("INSUFFICIENT_OVERLAP")
    return IncidentObservabilityMatch(
        provider=provider,
        fixture_id=fixture_id,
        matched=matched,
        score=min(score, 100),
        signal_categories=tuple(signal_overlap or observed.signal_categories),
        service_categories=tuple(service_overlap or observed.affected_service_categories),
        telemetry_buckets=tuple(
            bucket for bucket in observed.telemetry_buckets if _safe_bucket(bucket)
        ),
        reason_codes=tuple(reasons),
        evidence_hash=evidence_hash,
    )


def _provider_payload(
    provider: str,
    signal: IncidentSignal,
    payload: Mapping[str, object],
) -> Mapping[str, object]:
    if provider in {"honeycomb", "new_relic", "custom_json"}:
        if "schema_version" in payload and "signal_categories" in payload:
            return payload
        service = _first_string(payload, ("service", "service_category"), "unknown")
        category = _category_from_payload(payload, signal)
        return {
            "incident_id": _first_string(payload, ("incident_id", "id"), signal.incident_id),
            "schema_version": "1.0",
            "source": "custom",
            "status": _first_string(payload, ("status", "state"), signal.status),
            "severity": _first_string(payload, ("severity", "level"), signal.severity),
            "started_at": _first_string(payload, ("started_at", "created_at"), signal.started_at),
            "detected_at": _first_string(
                payload,
                ("detected_at", "created_at"),
                signal.detected_at,
            ),
            "resolved_at": None,
            "affected_service_categories": [service],
            "signal_categories": [category],
            "telemetry_buckets": [f"{provider}:fixture"],
            "public_safe_summary": f"{provider} fixture reduced to public-safe buckets.",
        }
    return payload


def _fallback_signal(
    signal: IncidentSignal,
    provider: str,
    payload: Mapping[str, object],
) -> IncidentSignal:
    category = _category_from_payload(payload, signal)
    service = _first_string(payload, ("service", "service_category"), "unknown")
    return IncidentSignal(
        incident_id=signal.incident_id,
        schema_version=signal.schema_version,
        source=provider if provider != "custom_json" else "custom",
        status=_first_string(payload, ("status", "state"), "unknown"),
        severity=_first_string(payload, ("severity", "level"), "medium"),
        started_at=signal.started_at,
        detected_at=signal.detected_at,
        resolved_at=None,
        affected_service_categories=(service,),
        signal_categories=(category,),
        telemetry_buckets=(f"{provider}:fixture",),
        public_safe_summary=f"{provider} fixture reduced to public-safe buckets.",
    )


def _category_from_payload(payload: Mapping[str, object], signal: IncidentSignal) -> str:
    for key in ("category", "metric", "metric_name", "signal"):
        value = payload.get(key)
        if isinstance(value, str) and value in signal.signal_categories:
            return value
    metrics = payload.get("metrics")
    if isinstance(metrics, list):
        for item in cast(list[object], metrics):
            if isinstance(item, dict):
                value = cast(Mapping[str, object], item).get("name")
                if isinstance(value, str) and value in signal.signal_categories:
                    return value
    return signal.signal_categories[0]


def _redacted_json_safe(value: object) -> object:
    if isinstance(value, str):
        return scan_and_redact(value, "incident.observability.fixture").text
    if isinstance(value, list):
        return [_redacted_json_safe(item) for item in cast(list[object], value)]
    if isinstance(value, dict):
        entries = cast(Mapping[object, object], value).items()
        return {
            str(key): _redacted_json_safe(item)
            for key, item in entries
        }
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)


def _hash_json(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _first_string(payload: Mapping[str, object], keys: tuple[str, ...], default: str) -> str:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return default


def _safe_bucket(value: str) -> bool:
    lowered = value.lower()
    return "stack trace" not in lowered and "raw log" not in lowered


def _string(payload: Mapping[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise IncidentObservabilityError(f"{key} must be a non-empty string")
    return value.strip()


def _tuple(payload: Mapping[str, object], key: str) -> tuple[str, ...]:
    value = payload.get(key, [])
    if not isinstance(value, list):
        raise IncidentObservabilityError(f"{key} must be a list")
    result: list[str] = []
    for item in cast(list[object], value):
        if isinstance(item, str) and item.strip():
            result.append(item.strip())
    return tuple(result)


def _match_from_dict(payload: Mapping[str, object]) -> IncidentObservabilityMatch:
    return IncidentObservabilityMatch(
        provider=_string(payload, "provider"),
        fixture_id=_string(payload, "fixture_id"),
        matched=bool(payload.get("matched", False)),
        score=_int_value(payload, "score"),
        signal_categories=_tuple(payload, "signal_categories"),
        service_categories=_tuple(payload, "service_categories"),
        telemetry_buckets=_tuple(payload, "telemetry_buckets"),
        reason_codes=_tuple(payload, "reason_codes"),
        evidence_hash=_string(payload, "evidence_hash"),
    )


def _int_value(payload: Mapping[str, object], key: str) -> int:
    value = payload.get(key, 0)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return 0
