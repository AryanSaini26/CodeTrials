"""Gateway incident integration (Phase 19).

Feeds blocked calls, killed sessions, quarantined tools, credential-scope violations, and data-flow
violations into Incident Forensics as aggregate signals. Public-safe: incident category buckets,
severities, reason codes, and hashes — never raw traces or private data.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.gateway.common import make_id


@dataclass(frozen=True, slots=True)
class IncidentSignal:
    signal_id: str
    category: str
    severity: str
    reason_codes: tuple[str, ...]
    evidence_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "signal_id": self.signal_id,
            "category": self.category,
            "severity": self.severity,
            "reason_codes": list(self.reason_codes),
            "evidence_hash": self.evidence_hash,
        }


@dataclass(frozen=True, slots=True)
class IncidentFeedback:
    feedback_id: str
    signals: tuple[IncidentSignal, ...]
    risk_increase_bucket: str
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "feedback_id": self.feedback_id,
            "signals": [s.to_dict() for s in self.signals],
            "risk_increase_bucket": self.risk_increase_bucket,
            "reason_codes": list(self.reason_codes),
        }


def _signal(category: str, severity: str, reason_codes: tuple[str, ...], seed: object
            ) -> IncidentSignal:
    from codetrials.gateway.common import hash_obj

    return IncidentSignal(
        signal_id=make_id("ctgwsig", [category, seed]),
        category=category, severity=severity, reason_codes=reason_codes,
        evidence_hash=hash_obj(seed))


def build_incident_feedback(
    *,
    call_decision: dict[str, object] | None = None,
    dataflow: dict[str, object] | None = None,
    quarantine: dict[str, object] | None = None,
    kill_event: dict[str, object] | None = None,
) -> IncidentFeedback:
    signals: list[IncidentSignal] = []
    reason_codes: list[str] = []

    if call_decision and str(call_decision.get("decision")) in {
            "gateway_block", "gateway_dataflow_blocked", "gateway_revoke_credential"}:
        codes = tuple(str(c) for c in cast(
            "list[object]", call_decision.get("reason_codes", [])))
        signals.append(_signal("blocked_tool_call", "high", codes, call_decision))
        reason_codes.extend(codes)
    if dataflow and str(dataflow.get("decision")) == "gateway_dataflow_blocked":
        signals.append(_signal("blocked_exfiltration_path", "critical",
                               ("GATEWAY_SECRET_TO_NETWORK_BLOCKED",), dataflow))
        reason_codes.append("GATEWAY_SECRET_TO_NETWORK_BLOCKED")
    if quarantine:
        signals.append(_signal("quarantined_tool", "high",
                               (str(quarantine.get("reason_code", "")),), quarantine))
        reason_codes.append(str(quarantine.get("reason_code", "")))
    if kill_event:
        signals.append(_signal("killed_session", "critical",
                               ("GATEWAY_KILL_SWITCH_TRIGGERED",), kill_event))
        reason_codes.append("GATEWAY_KILL_SWITCH_TRIGGERED")

    critical = sum(1 for s in signals if s.severity == "critical")
    if critical >= 1:
        risk = "high"
    elif signals:
        risk = "medium"
    else:
        risk = "none"
    return IncidentFeedback(
        feedback_id=make_id("ctgwinc", [sorted(s.category for s in signals)]),
        signals=tuple(signals), risk_increase_bucket=risk,
        reason_codes=tuple(c for c in dict.fromkeys(reason_codes) if c))


def incident_feedback_from_dict(raw: dict[str, object]) -> IncidentFeedback:
    signals_raw = cast("list[object]", raw.get("signals", []))
    signals = tuple(
        IncidentSignal(
            signal_id=str(cast("dict[str, object]", s).get("signal_id", "")),
            category=str(cast("dict[str, object]", s).get("category", "unknown")),
            severity=str(cast("dict[str, object]", s).get("severity", "medium")),
            reason_codes=tuple(str(x) for x in cast(
                "list[object]", cast("dict[str, object]", s).get("reason_codes", []))),
            evidence_hash=str(cast("dict[str, object]", s).get("evidence_hash", "")))
        for s in signals_raw if isinstance(s, dict))
    return IncidentFeedback(
        feedback_id=str(raw.get("feedback_id", "")),
        signals=signals,
        risk_increase_bucket=str(raw.get("risk_increase_bucket", "none")),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))))


def explain_incident_feedback(feedback: IncidentFeedback) -> str:
    return (
        f"Incident feedback {feedback.feedback_id}: {len(feedback.signals)} signals, "
        f"risk increase {feedback.risk_increase_bucket}."
    )
