# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 7: Live assurance feedback loop and passport degradation."""

from __future__ import annotations

from codetrials.exchange import feedback as fb
from codetrials.exchange.authority import AuthorityEnvelope
from codetrials.exchange.passport import EvidenceSource
from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys


def _authority() -> AuthorityEnvelope:
    return AuthorityEnvelope(
        "organization", "sha256:agent", ("repository_read", "repository_write"),
        "single_repository", "direct", "active", "valid", ("EXCHANGE_AUTHORITY_VALID",))


def _healthy() -> tuple[EvidenceSource, ...]:
    return (
        EvidenceSource("contract", "healthy", "fresh"),
        EvidenceSource("identity", "healthy", "fresh"),
        EvidenceSource("trust", "healthy", "fresh"),
    )


def test_adapters_map_source_free_verdicts() -> None:
    assert fb.evidence_from_contract_status("breached").status == "breached"
    assert fb.evidence_from_contract_status("warning").status == "degraded"
    assert fb.evidence_from_contract_status("nonsense").status == "missing"
    assert fb.evidence_from_control_tower("incident").status == "breached"
    assert fb.evidence_from_control_tower("watch").status == "degraded"


def test_apply_signals_replaces_source() -> None:
    updated = fb.apply_signals(
        _healthy(), (fb.AssuranceSignal("contract", "breached", "fresh"),))
    by_source = {item.source: item for item in updated}
    assert by_source["contract"].status == "breached"
    assert by_source["identity"].status == "healthy"


def test_degradation_triggers_revocation() -> None:
    after = fb.apply_signals(_healthy(), (fb.AssuranceSignal("contract", "breached"),))
    event = fb.evaluate_degradation(
        subject_hash="sha256:agent", before_evidence=_healthy(), after_evidence=after,
        authority=_authority())
    assert event.degraded
    assert event.revoke_required
    assert event.before_posture == "healthy"
    assert event.after_posture == "blocked"
    assert "EXCHANGE_PASSPORT_REVOKED" in event.reason_codes
    assert find_raw_exchange_keys(event.to_public_dict()) == []
    assert_exchange_public_artifact(event.to_public_dict(), source="degradation.json")


def test_minor_degradation_does_not_force_revocation() -> None:
    after = fb.apply_signals(_healthy(), (fb.AssuranceSignal("trust", "degraded"),))
    event = fb.evaluate_degradation(
        subject_hash="sha256:agent", before_evidence=_healthy(), after_evidence=after,
        authority=_authority())
    # healthy -> restricted is a degradation, but read permits still hold, so no forced revoke.
    assert event.degraded
    assert event.after_posture == "restricted"
    assert not event.revoke_required


def test_no_change_is_not_degraded() -> None:
    event = fb.evaluate_degradation(
        subject_hash="sha256:agent", before_evidence=_healthy(), after_evidence=_healthy(),
        authority=_authority())
    assert not event.degraded
    assert not event.revoke_required


def test_control_tower_rollup_is_source_free() -> None:
    rollup = fb.posture_rollup(
        ["healthy", "healthy", "restricted", "blocked", "insufficient_evidence", "mystery"])
    assert rollup["total"] == 6
    counts = rollup["counts"]
    assert counts["healthy"] == 2
    assert counts["insufficient_evidence"] == 2  # "mystery" folds into insufficient
    assert rollup["degraded_total"] == 3
    assert_exchange_public_artifact(rollup, source="rollup.json")
