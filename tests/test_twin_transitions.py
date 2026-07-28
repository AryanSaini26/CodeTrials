from __future__ import annotations

import pytest

from codetrials.transactions.effects.schema import SideEffectContract
from codetrials.transactions.participants import ParticipantCapabilityManifest
from codetrials.twin.systems.participants import import_participant_manifest
from codetrials.twin.transitions.completeness import report_completeness
from codetrials.twin.transitions.composition import compose_transitions


def effect(
    operation: str,
    resource: str,
    *,
    reconciliation: bool = True,
) -> SideEffectContract:
    return SideEffectContract(
        contract_id=f"contract-{operation}",
        participant_id="legacy-participant",
        operation_category=operation,
        effect_class="idempotent_write",
        resource_class=resource,
        idempotency_support=["key"],
        precondition_support=["version_matches"],
        commit_support=True,
        reconciliation_support=reconciliation,
    )


def manifest(*contracts: SideEffectContract) -> ParticipantCapabilityManifest:
    return ParticipantCapabilityManifest(
        participant_id="legacy-participant",
        participant_category="deployment",
        operations=list(contracts),
        supported_preconditions=["version_matches"],
        supports_reconciliation=True,
        conformance_status="fixture_passed",
        limitations=["fixture_only"],
    )


def test_manifest_and_effect_import_preserve_trust_and_bindings() -> None:
    machine, imported = import_participant_manifest(
        manifest(effect("deploy", "environment"))
    )
    assert machine.trust_status == "fixture_passed"
    assert machine.states == ("available", "degraded", "unavailable")
    assert {item.category for item in machine.transitions} == {
        "operation",
        "failure",
        "recovery",
    }
    contract = imported[0]
    assert contract.origin_contract_hash is not None
    assert contract.authority_requirement == "scoped_authority"
    assert contract.nondeterministic is True
    assert contract.resource_reads == ("resource-category:environment",)
    assert contract.resource_writes == ("resource-category:environment",)
    assert contract.unmodeled_outcomes == ()


def test_concurrent_composition_detects_conflicts_and_independence() -> None:
    _, imported = import_participant_manifest(
        manifest(
            effect("deploy", "environment"),
            effect("update_record", "change_record"),
            effect("rollback", "environment"),
        )
    )
    composition = compose_transitions(
        imported,
        failure_transition_ids=("participant-failure",),
        environment_interference_ids=("network-partition",),
    )
    assert len(composition.conflicting_pairs) == 1
    assert len(composition.independent_pairs) == 2
    assert composition.failure_transition_ids == ("participant-failure",)
    assert composition.environment_interference_ids == ("network-partition",)


def test_unmodeled_outcomes_remain_visible_and_incomplete() -> None:
    _, imported = import_participant_manifest(
        manifest(effect("deploy", "environment", reconciliation=False))
    )
    report = report_completeness(imported)
    assert report.complete is False
    assert report.modeled_transition_count == 1
    assert report.nondeterministic_transition_count == 1
    assert "outcome_after_lost_response" in report.unmodeled_outcomes[0]


def test_participant_state_machine_rejects_unknown_states() -> None:
    machine, _ = import_participant_manifest(manifest(effect("deploy", "environment")))
    with pytest.raises(ValueError, match="unknown state"):
        machine.model_copy(
            update={
                "transitions": (
                    machine.transitions[0].model_copy(update={"source_state": "missing"}),
                )
            }
        ).__class__.model_validate(
            machine.model_copy(
                update={
                    "transitions": (
                        machine.transitions[0].model_copy(update={"source_state": "missing"}),
                    )
                }
            ).model_dump()
        )
