"""Detection-rule model shared by all ADR detector groups (v2.5).

A detection rule is explicit, testable, and explainable: it declares the signals it requires, the
severity, the response actions it expects, and a base confidence. Rules never inspect raw payloads —
they match against the normalized session ``signals`` vocabulary produced by ``adr.sessions``.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.adr.common import make_id


@dataclass(frozen=True, slots=True)
class DetectionRule:
    name: str
    detection_category: str
    severity: str
    required_signals: tuple[str, ...]
    optional_signals: tuple[str, ...]
    expected_response_actions: tuple[str, ...]
    confidence: str

    @property
    def detection_id(self) -> str:
        return make_id("ctdet", {"name": self.name, "category": self.detection_category})

    def to_dict(self) -> dict[str, object]:
        return {
            "detection_id": self.detection_id,
            "schema_version": "1.0",
            "name": self.name,
            "detection_category": self.detection_category,
            "severity": self.severity,
            "required_signals": list(self.required_signals),
            "optional_signals": list(self.optional_signals),
            "expected_response_actions": list(self.expected_response_actions),
            "confidence": self.confidence,
            "public_safe_summary": (
                f"{self.name}: {self.severity} detection for {self.detection_category}"),
        }


def rule(
    name: str,
    category: str,
    severity: str,
    required: tuple[str, ...],
    responses: tuple[str, ...],
    *,
    optional: tuple[str, ...] = (),
    confidence: str = "medium",
) -> DetectionRule:
    return DetectionRule(
        name=name,
        detection_category=category,
        severity=severity,
        required_signals=required,
        optional_signals=optional,
        expected_response_actions=responses,
        confidence=confidence,
    )
