"""ADR detection registry (Phase 10).

Aggregates the detector groups into a single explicit, testable, exportable catalog. Every detection
has a severity, expected response actions, and a base confidence. Matching is signal-based: a
detection fires on a session when all of its required signals are present.
"""

from __future__ import annotations

from codetrials.adr.detectors import ALL_SPECS, DetectionRule
from codetrials.adr.reasons import DETECTION_CATEGORIES, RESPONSE_ACTIONS, SEVERITIES

_BY_NAME: dict[str, DetectionRule] = {spec.name: spec for spec in ALL_SPECS}
_BY_ID: dict[str, DetectionRule] = {spec.detection_id: spec for spec in ALL_SPECS}


def catalog() -> tuple[DetectionRule, ...]:
    return ALL_SPECS


def get_detection(identifier: str) -> DetectionRule | None:
    return _BY_ID.get(identifier) or _BY_NAME.get(identifier)


def detections_for_category(category: str) -> list[DetectionRule]:
    return [spec for spec in ALL_SPECS if spec.detection_category == category]


def export_catalog() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "kind": "adr_detection_catalog",
        "count": len(ALL_SPECS),
        "detections": [spec.to_dict() for spec in ALL_SPECS],
    }


def validate_catalog() -> tuple[bool, list[str]]:
    """Validate every detection has a known category, severity, and valid response actions."""
    errors: list[str] = []
    known_categories = set(DETECTION_CATEGORIES)
    known_actions = set(RESPONSE_ACTIONS)
    known_severities = set(SEVERITIES)
    seen: set[str] = set()
    for spec in ALL_SPECS:
        if spec.name in seen:
            errors.append(f"duplicate detection name: {spec.name}")
        seen.add(spec.name)
        if spec.detection_category not in known_categories:
            errors.append(f"{spec.name}: unknown category {spec.detection_category}")
        if spec.severity not in known_severities:
            errors.append(f"{spec.name}: unknown severity {spec.severity}")
        if not spec.required_signals:
            errors.append(f"{spec.name}: no required signals")
        if not spec.expected_response_actions:
            errors.append(f"{spec.name}: no expected response actions")
        for action in spec.expected_response_actions:
            if action not in known_actions:
                errors.append(f"{spec.name}: unknown response action {action}")
    return (not errors), errors


def matches(spec: DetectionRule, signals: set[str]) -> bool:
    return set(spec.required_signals).issubset(signals)


def confidence_for(spec: DetectionRule, signals: set[str]) -> str:
    """Escalate base confidence when optional corroborating signals are present."""
    if spec.optional_signals and set(spec.optional_signals) & signals:
        order = ("low", "medium", "high")
        idx = min(order.index(spec.confidence) + 1, len(order) - 1)
        return order[idx]
    return spec.confidence
