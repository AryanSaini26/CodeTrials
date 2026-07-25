from __future__ import annotations

import json
from pathlib import Path

import yaml
from typer.testing import CliRunner

from codetrials.attestation.appraisal import (
    AppraisalPolicy,
    appraise_evidence,
    appraise_for_relying_party,
    compile_policy,
    explain_result,
    negotiate_policy,
    verify_runtime_attestation_result,
)
from codetrials.attestation.manifests import RuntimeManifestInput, build_runtime_manifest
from codetrials.attestation.manifests.runtime import ModelIdentity, ToolBundleIdentity
from codetrials.attestation.providers import (
    AttestationEvidence,
    DeterministicFixtureProvider,
    EvidenceRequest,
)
from codetrials.attestation.references import ReferenceValueSet, build_reference_values
from codetrials.cli import app
from codetrials.exchange.signing import FixtureProvider

NONCE = "0123456789abcdef"


def _references_and_evidence() -> tuple[ReferenceValueSet, AttestationEvidence]:
    manifest = build_runtime_manifest(
        RuntimeManifestInput(
            agent_identity_hash="sha256:" + "1" * 64,
            artifact_digest="sha256:" + "2" * 64,
            model=ModelIdentity(
                provider_category="fixture",
                family_category="coding",
                artifact_digest="sha256:" + "3" * 64,
                runtime_engine_digest="sha256:" + "4" * 64,
            ),
            tools=ToolBundleIdentity(
                descriptor_hashes=["sha256:" + "5" * 64],
                allowed_categories=["source_control"],
                permission_profile="least_privilege",
            ),
            configuration={"mode": "strict"},
            policy={"profile": "enterprise"},
            dependency_manifest_digest="sha256:" + "6" * 64,
            passport_hash="sha256:" + "7" * 64,
            agent_card_hash="sha256:" + "8" * 64,
            authority_hash="sha256:" + "9" * 64,
            expected_platform="fixture-runtime",
            expected_tee="fixture-runtime",
            minimum_tcb="current",
            valid_from="2026-01-01T00:00:00Z",
            valid_until="2026-01-01T01:00:00Z",
        )
    )
    references = build_reference_values(manifest)
    measurements = {
        value.component_type: value.digest for value in references.values
    }
    request = EvidenceRequest(nonce=NONCE, expected_measurements=measurements)
    provider = DeterministicFixtureProvider()
    evidence = provider.normalize_claims(provider.request_evidence(request), request)
    evidence = evidence.model_copy(update={"limitations": []})
    return references, evidence


def _policy(reference_set_id: str, **updates: object) -> AppraisalPolicy:
    value: dict[str, object] = {
        "policy_id": "strict",
        "accepted_providers": ["fixture"],
        "required_evidence": ["codetrials-fixture-v1"],
        "accepted_platforms": ["fixture-runtime"],
        "required_tee": "fixture-runtime",
        "reference_value_sets": [reference_set_id],
        "debug_policy": "deny",
        "minimum_tcb": "current",
        "maximum_evidence_age_seconds": 300,
        "require_provenance": True,
        "failure_behavior": "deny",
    }
    value.update(updates)
    return AppraisalPolicy.model_validate(value)


def test_policy_compilation_is_deterministic() -> None:
    references, _ = _references_and_evidence()
    first = compile_policy(_policy(references.set_id))
    second = compile_policy(_policy(references.set_id))
    assert first.policy_hash == second.policy_hash


def test_evidence_appraisal_is_signed_explainable_and_admitted() -> None:
    references, evidence = _references_and_evidence()
    signer = FixtureProvider()
    result = appraise_evidence(
        evidence,
        references,
        _policy(references.set_id),
        provenance_valid=True,
        provider=signer,
    )
    assert result.status == "verified"
    assert verify_runtime_attestation_result(result, signer)
    assert appraise_for_relying_party(result, signer).decision == "admit"
    assert explain_result(result)["required_next_action"] == (
        "issue_attested_workload_identity"
    )


def test_unknown_measurement_and_debug_never_admit() -> None:
    references, evidence = _references_and_evidence()
    evidence = evidence.model_copy(
        update={
            "debug": True,
            "measurements": {"unknown": "sha256:" + "f" * 64},
        }
    )
    result = appraise_evidence(
        evidence,
        references,
        _policy(references.set_id),
        provenance_valid=True,
    )
    assert result.status == "denied"
    assert "measurement:unknown" in result.failed_claims
    assert "debug_policy_satisfied" in result.failed_claims


def test_policy_negotiation_rejects_every_downgrade() -> None:
    references, _ = _references_and_evidence()
    required = _policy(references.set_id, required_components=["tee"])
    weaker = _policy(
        references.set_id,
        accepted_providers=["fixture", "unknown"],
        required_components=[],
        require_provenance=False,
        debug_policy="allow",
        maximum_evidence_age_seconds=600,
    )
    negotiation = negotiate_policy(required, weaker)
    assert not negotiation.accepted
    assert {
        "provider_trust_would_expand",
        "required_component_would_be_removed",
        "provenance_requirement_would_be_removed",
        "debug_policy_would_be_weakened",
        "freshness_window_would_expand",
    }.issubset(negotiation.reasons)


def test_tampered_result_is_denied_by_relying_party() -> None:
    references, evidence = _references_and_evidence()
    signer = FixtureProvider()
    result = appraise_evidence(
        evidence,
        references,
        _policy(references.set_id),
        provenance_valid=True,
        provider=signer,
    )
    tampered = result.model_copy(update={"status": "denied"})
    appraisal = appraise_for_relying_party(tampered, signer)
    assert appraisal.decision == "deny"
    assert appraisal.reasons == ["runtime_attestation_signature_invalid"]


def test_attestation_verify_cli_writes_contained_result(tmp_path: Path) -> None:
    references, evidence = _references_and_evidence()
    policy = _policy(references.set_id)
    evidence_path = tmp_path / "evidence.json"
    references_path = tmp_path / "references.json"
    policy_path = tmp_path / "policy.yaml"
    evidence_path.write_text(
        json.dumps(evidence.model_dump(mode="json")),
        encoding="utf-8",
    )
    references_path.write_text(
        json.dumps(references.model_dump(mode="json")),
        encoding="utf-8",
    )
    policy_path.write_text(
        yaml.safe_dump(policy.model_dump(mode="json")),
        encoding="utf-8",
    )
    result = CliRunner().invoke(
        app,
        [
            "attestation",
            "verify",
            "--evidence",
            str(evidence_path),
            "--references",
            str(references_path),
            "--policy",
            str(policy_path),
            "--provenance-valid",
        ],
    )
    assert result.exit_code == 0
    assert '"status": "verified"' in result.stdout
