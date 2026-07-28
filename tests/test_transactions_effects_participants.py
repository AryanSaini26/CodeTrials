from __future__ import annotations

import pytest

from codetrials.transactions.effects import (
    SideEffectContract,
    classify_effect,
    classify_guarantee,
    validate_effect_contract,
)
from codetrials.transactions.effects.contracts import build_effect_contract
from codetrials.transactions.participants import (
    DeclaredDiscoveryAdapter,
    FixtureDiscoveryAdapter,
    ParticipantCapabilityManifest,
    ParticipantRegistry,
    run_participant_conformance,
)
from codetrials.transactions.participants.health import check_participant_health


def _contract(**changes: object) -> SideEffectContract:
    values: dict[str, object] = {
        "participant_id": "github-fixture",
        "operation_category": "create_check",
        "effect_class": "idempotent_write",
        "resource_class": "repository",
        "idempotency_support": ["idempotency_key"],
        "precondition_support": ["commit_sha"],
        "commit_support": True,
        "reconciliation_support": True,
        "limitations": ["fixture_only"],
    }
    values.update(changes)
    return build_effect_contract(**values)


def _manifest(status: str = "declared_untrusted") -> ParticipantCapabilityManifest:
    return ParticipantCapabilityManifest(
        participant_id="github-fixture",
        participant_category="github",
        operations=[_contract()],
        supported_preconditions=["commit_sha"],
        supports_reconciliation=True,
        conformance_status=status,  # type: ignore[arg-type]
        limitations=["fixture_only"],
    )


def test_effect_classification_is_deterministic_and_conservative() -> None:
    assert classify_effect("read", mutates=False).effect_class == "read_only"
    assert (
        classify_effect(
            "update",
            mutates=True,
            idempotency_primitives=("compare_and_set",),
        ).effect_class
        == "conditionally_idempotent_write"
    )
    assert classify_effect("custom", mutates=True).effect_class == "unknown"


def test_contract_consistency_and_honest_guarantee() -> None:
    contract = _contract()
    assert not validate_effect_contract(contract)
    assert classify_guarantee(contract, conformance_status="declared_untrusted") == "unsupported"
    assert classify_guarantee(contract, conformance_status="fixture_passed") == "effectively_once"
    invalid = contract.model_copy(update={
        "effect_class": "irreversible",
        "irreversible": True,
        "required_approval": False,
        "compensation_support": True,
    })
    errors = validate_effect_contract(invalid)
    assert any("approval" in item for item in errors)
    assert any("compensation" in item for item in errors)


def test_registry_requires_conformance_and_rejects_duplicates() -> None:
    registry = ParticipantRegistry()
    registry.register(_manifest())
    with pytest.raises(ValueError, match="not conformant"):
        registry.get("github-fixture")
    with pytest.raises(ValueError, match="already registered"):
        registry.register(_manifest())
    registry.register(_manifest("fixture_passed"), replace=True)
    assert registry.get("github-fixture").participant_category == "github"
    assert registry.compatible(
        "github-fixture",
        operation_category="create_check",
        requested_guarantee="effectively_once",
    )


def test_discovery_marks_declarations_untrusted_until_fixture_conformance() -> None:
    observed = _manifest("observed_passed")
    declared = DeclaredDiscoveryAdapter([observed]).discover()[0]
    assert declared.conformance_status == "declared_untrusted"
    fixture = FixtureDiscoveryAdapter([declared]).discover()[0]
    assert fixture.conformance_status == "fixture_passed"


def test_health_compatibility_and_conformance_report() -> None:
    manifest = _manifest("fixture_passed")
    health = check_participant_health(
        manifest, available=True, required_operations=("create_check",)
    )
    assert health.compatibility_status == "compatible"
    unavailable = check_participant_health(manifest, available=False)
    assert unavailable.status == "unavailable"
    report = run_participant_conformance(
        manifest, {"idempotency": True, "reconciliation": True}
    )
    assert report.status == "passed"
    failed = run_participant_conformance(manifest, {"idempotency": False})
    assert failed.status == "failed"
