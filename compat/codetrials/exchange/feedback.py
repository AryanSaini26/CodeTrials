"""Live assurance feedback loop and passport degradation (Trials 048-051).

A passport is a claim about an agent's trustworthiness at a moment in time. The moment changes: a
contract breaches, the control tower raises an incident signal, evidence goes stale. This module
closes the loop. It ingests source-free assurance signals from existing CodeTrials systems
(contracts, control tower), folds them into the evidence set, recompiles posture, and detects
*degradation* — a posture that has worsened enough that outstanding permits must be revoked and
future admissions must narrow. CodeTrials does not re-implement the underlying detectors; it
consumes their source-free verdicts. Degradation always fails closed: when in doubt, revoke.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from codetrials.exchange.authority import AuthorityEnvelope
from codetrials.exchange.passport import EvidenceSource, compile_posture
from codetrials.exchange.policy import posture_rank

# A posture at or below this rank can no longer support an outstanding allow-permit.
_REVOKE_THRESHOLD = posture_rank("restricted")

# Map an existing system's source-free verdict onto an evidence status.
_CONTRACT_STATUS: dict[str, str] = {
    "healthy": "healthy", "passing": "healthy", "warning": "degraded", "degraded": "degraded",
    "breached": "breached", "failing": "breached", "unknown": "missing"}
_CONTROL_TOWER_SIGNAL: dict[str, str] = {
    "clear": "healthy", "watch": "degraded", "elevated": "degraded", "incident": "breached",
    "unknown": "missing"}


@dataclass(frozen=True, slots=True)
class AssuranceSignal:
    """A source-free verdict emitted by an existing CodeTrials system."""

    source: str
    status: str
    freshness: str = "fresh"


def evidence_from_contract_status(status: str, *, freshness: str = "fresh") -> EvidenceSource:
    """Adapter: turn an assurance-contract status into a source-free evidence summary."""
    return EvidenceSource("contract", _CONTRACT_STATUS.get(status, "missing"), freshness)


def evidence_from_control_tower(signal: str, *, freshness: str = "fresh") -> EvidenceSource:
    """Adapter: turn a control-tower incident signal into a source-free evidence summary."""
    return EvidenceSource("control_tower", _CONTROL_TOWER_SIGNAL.get(signal, "missing"), freshness)


def apply_signals(
    evidence: Sequence[EvidenceSource], signals: Sequence[AssuranceSignal],
) -> tuple[EvidenceSource, ...]:
    """Fold new signals into the evidence set, replacing any prior entry for the same source."""
    merged: dict[str, EvidenceSource] = {item.source: item.normalized() for item in evidence}
    for signal in signals:
        merged[signal.source] = EvidenceSource(
            signal.source, signal.status, signal.freshness).normalized()
    return tuple(merged[source] for source in sorted(merged))


@dataclass(frozen=True, slots=True)
class DegradationEvent:
    subject_hash: str
    before_posture: str
    after_posture: str
    degraded: bool
    revoke_required: bool
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "subject_hash": self.subject_hash,
            "before_posture": self.before_posture,
            "after_posture": self.after_posture,
            "degraded": self.degraded,
            "revoke_required": self.revoke_required,
            "reason_codes": list(self.reason_codes),
            "label": "local_demo",
            "privacy": "source-free posture degradation event; buckets and reason codes only",
        }


def evaluate_degradation(
    *,
    subject_hash: str,
    before_evidence: Sequence[EvidenceSource],
    after_evidence: Sequence[EvidenceSource],
    authority: AuthorityEnvelope,
) -> DegradationEvent:
    """Recompile posture from updated evidence and decide whether to revoke outstanding permits."""
    before = compile_posture(before_evidence, authority)
    after = compile_posture(after_evidence, authority)
    degraded = posture_rank(after.posture) < posture_rank(before.posture)
    # Fail closed: any drop into (or below) an approval-required posture revokes live permits.
    revoke_required = degraded and posture_rank(after.posture) < _REVOKE_THRESHOLD
    reason_codes: list[str] = []
    if degraded:
        reason_codes.extend(after.reason_codes)
    if revoke_required:
        reason_codes.append("EXCHANGE_PASSPORT_REVOKED")
    if not reason_codes:
        reason_codes.append("EXCHANGE_PASSPORT_VALID")
    return DegradationEvent(
        subject_hash=subject_hash, before_posture=before.posture, after_posture=after.posture,
        degraded=degraded, revoke_required=revoke_required,
        reason_codes=tuple(dict.fromkeys(reason_codes)))


def posture_rollup(postures: Sequence[str]) -> dict[str, object]:
    """Source-free control-tower rollup: counts of agents per posture bucket (no identities)."""
    buckets = ("healthy", "restricted", "approval_required", "blocked", "insufficient_evidence")
    counts = {bucket: 0 for bucket in buckets}
    for posture in postures:
        key = posture if posture in counts else "insufficient_evidence"
        counts[key] += 1
    degraded = counts["approval_required"] + counts["blocked"] + counts["insufficient_evidence"]
    return {
        "schema_version": "1.0",
        "total": len(postures),
        "counts": counts,
        "degraded_total": degraded,
        "label": "local_demo",
        "privacy": "source-free posture rollup; aggregate counts and buckets only",
    }
