# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportCallIssue=false, reportPrivateUsage=false
"""Batch 6: Federated trust bundles, cross-org assurance proofs, independent verification."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.exchange import federation as fed
from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys
from codetrials.exchange.schemas import validate_artifact
from codetrials.external_verify import _verify_artifact


def _issuers() -> tuple[fed.Issuer, ...]:
    return (
        fed.Issuer("sha256:issuer-a", "key-a", "fp:aaaa", "self"),
        fed.Issuer("sha256:issuer-b", "key-b", "fp:bbbb", "partner"),
    )


def _bundle(**over: object) -> dict[str, object]:
    return fed.build_trust_bundle(_issuers(), **over)


def test_trust_bundle_roundtrip_and_schema() -> None:
    bundle = _bundle()
    assert validate_artifact("trust_bundle", bundle)["valid"]
    assert find_raw_exchange_keys(bundle) == []
    assert_exchange_public_artifact(bundle, source="bundle.json")
    assert fed.verify_trust_bundle(bundle)
    assert fed.is_issuer_trusted(bundle, "sha256:issuer-a")
    assert fed.issuer_trust_tier(bundle, "sha256:issuer-b") == "partner"


def test_trust_bundle_tamper_and_revocation() -> None:
    tampered = _bundle()
    tampered["issuers"] = []
    assert not fed.verify_trust_bundle(tampered)
    assert not fed.is_issuer_trusted(tampered, "sha256:issuer-a")

    revoked = _bundle(revoked_issuers=("sha256:issuer-a",))
    assert not fed.is_issuer_trusted(revoked, "sha256:issuer-a")
    assert fed.is_issuer_trusted(revoked, "sha256:issuer-b")


def test_unknown_issuer_is_untrusted() -> None:
    bundle = _bundle()
    assert not fed.is_issuer_trusted(bundle, "sha256:stranger")
    assert fed.issuer_trust_tier(bundle, "sha256:stranger") == "unknown"


def _proof(**over: object) -> dict[str, object]:
    base = {
        "subject_hash": "sha256:agent", "issuer_hash": "sha256:issuer-b",
        "home_trust_domain_hash": "sha256:orgA", "relying_audience": "enterprise-github",
        "decision": "allow", "capability_category": "repository_read",
        "protected_surface": "github", "posture": "healthy", "request_hash": "sha256:req",
    }
    base.update(over)
    return fed.build_assurance_proof(**base)  # type: ignore[arg-type]


def test_cross_org_proof_verifies_against_bundle() -> None:
    proof = _proof()
    assert_exchange_public_artifact(proof, source="proof.json")
    result = fed.verify_assurance_proof(
        proof, trust_bundle=_bundle(), relying_audience="enterprise-github")
    assert result.ok
    assert result.decision == "allow"
    assert result.trust_tier == "partner"


def test_cross_org_proof_failures() -> None:
    bundle = _bundle()
    # untrusted issuer
    stranger = _proof(issuer_hash="sha256:stranger")
    assert fed.verify_assurance_proof(
        stranger, trust_bundle=bundle,
        relying_audience="enterprise-github").proof_status == "untrusted_issuer"
    # audience mismatch
    assert fed.verify_assurance_proof(
        _proof(), trust_bundle=bundle,
        relying_audience="other").proof_status == "audience_mismatch"
    # tampered
    tampered = _proof()
    tampered["decision"] = "deny"
    assert fed.verify_assurance_proof(
        tampered, trust_bundle=bundle,
        relying_audience="enterprise-github").proof_status == "tampered"


def test_independent_verifier_recognizes_exchange_artifacts(tmp_path: Path) -> None:
    bundle_path = tmp_path / "trust-bundle.json"
    bundle_path.write_text(json.dumps(_bundle()), encoding="utf-8")
    bundle_result = _verify_artifact(bundle_path)
    assert bundle_result.ok
    assert bundle_result.artifact_type == "codetrials-exchange-trust-bundle"

    proof_path = tmp_path / "assurance-proof.json"
    proof_path.write_text(json.dumps(_proof()), encoding="utf-8")
    proof_result = _verify_artifact(proof_path)
    assert proof_result.ok
    assert proof_result.artifact_type == "codetrials-exchange-assurance-proof"

    # A tampered bundle fails the independent verifier.
    tampered = _bundle()
    tampered["issuers"] = []
    tampered_path = tmp_path / "bad-trust-bundle.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
    assert not _verify_artifact(tampered_path).ok
