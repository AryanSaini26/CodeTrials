from __future__ import annotations

from codetrials.attestation.composite import (
    ComponentEvidence,
    CompositeCompletenessPolicy,
    build_composite_evidence,
    evaluate_composite,
    verify_composite_result,
)
from codetrials.attestation.providers import (
    DeterministicFixtureProvider,
    EvidenceRequest,
)
from codetrials.exchange.signing import FixtureProvider

NONCE = "0123456789abcdef"


def _component(
    component_id: str,
    component_type: str,
    *,
    parent: str | None = None,
    freshness: float = 0,
) -> ComponentEvidence:
    request = EvidenceRequest(nonce=NONCE)
    provider = DeterministicFixtureProvider()
    evidence = provider.normalize_claims(provider.request_evidence(request), request)
    evidence = evidence.model_copy(
        update={"freshness_seconds": freshness, "limitations": []}
    )
    return ComponentEvidence.model_validate(
        {
            "component_id": component_id,
            "component_type": component_type,
            "parent_component_id": parent,
            "evidence": evidence,
        }
    )


def test_nested_composite_is_signed_and_weakest_link_trusted() -> None:
    components = [
        _component("vm", "vm"),
        _component("tee", "tee", parent="vm"),
        _component("workload", "workload", parent="tee"),
    ]
    composite = build_composite_evidence(NONCE, components)
    provider = FixtureProvider()
    result = evaluate_composite(
        composite,
        CompositeCompletenessPolicy(required_components=["vm", "tee", "workload"]),
        provider=provider,
    )
    assert result.status == "trusted"
    assert verify_composite_result(result, provider)


def test_gpu_is_optional_for_cpu_only_and_required_for_gpu_inference() -> None:
    composite = build_composite_evidence(
        NONCE,
        [_component("cpu", "cpu"), _component("workload", "workload")],
    )
    policy = CompositeCompletenessPolicy(
        required_components=["workload"],
        conditional_components={"gpu-confidential-inference": ["gpu"]},
    )
    assert evaluate_composite(composite, policy, context="cpu-only").status == "trusted"
    denied = evaluate_composite(
        composite,
        policy,
        context="gpu-confidential-inference",
    )
    assert denied.status == "denied"
    assert denied.component_outcomes[0].reasons == ["required_component_missing"]


def test_stale_required_component_denies_entire_composite() -> None:
    composite = build_composite_evidence(
        NONCE,
        [
            _component("tee", "tee"),
            _component("workload", "workload", freshness=301),
        ],
    )
    result = evaluate_composite(
        composite,
        CompositeCompletenessPolicy(
            required_components=["tee", "workload"],
            maximum_age_seconds=300,
        ),
    )
    assert result.status == "denied"
    assert any("evidence_stale" in item.reasons for item in result.component_outcomes)


def test_invalid_nested_parent_denies_composite() -> None:
    composite = build_composite_evidence(
        NONCE,
        [_component("workload", "workload", parent="missing-tee")],
    )
    assert not composite.relationships_valid
    result = evaluate_composite(
        composite,
        CompositeCompletenessPolicy(required_components=["workload"]),
    )
    assert result.status == "denied"
    assert any("unknown_parent" in reason for reason in result.component_outcomes[-1].reasons)


def test_required_hardware_rejects_fixture_evidence() -> None:
    composite = build_composite_evidence(NONCE, [_component("tee", "tee")])
    result = evaluate_composite(
        composite,
        CompositeCompletenessPolicy(
            required_components=["tee"],
            require_hardware_for=["tee"],
        ),
    )
    assert result.status == "denied"
    assert result.component_outcomes[0].reasons == ["hardware_attestation_required"]
