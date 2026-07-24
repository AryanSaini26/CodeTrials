from __future__ import annotations

from typer.testing import CliRunner

from codetrials.attestation.provenance import ArtifactIdentity, verify_provenance
from codetrials.attestation.provenance.verification import verify_result
from codetrials.cli import app
from codetrials.exchange.signing import FixtureProvider


def _artifact() -> ArtifactIdentity:
    return ArtifactIdentity(
        artifact_id="artifact-agent-image",
        artifact_type="oci_image",
        digest="sha256:" + "a" * 64,
        media_type="application/vnd.oci.image.manifest.v1+json",
        platform_category="linux-amd64",
    )


def _document() -> dict[str, object]:
    return {
        "_type": "https://in-toto.io/Statement/v1",
        "subject": [{"name": "anonymous-agent-image", "digest": {"sha256": "a" * 64}}],
        "predicateType": "https://slsa.dev/provenance/v1",
        "predicate": {
            "buildDefinition": {
                "buildType": "https://example.invalid/build/fixture",
                "externalParameters": {},
                "resolvedDependencies": [{"uri": "git+anonymous", "digest": {"sha1": "b" * 40}}],
            },
            "runDetails": {
                "builder": {"id": "https://builder.invalid/fixture"},
                "metadata": {"invocationId": "fixture-invocation"},
            },
        },
        "oci_manifest": {
            "schemaVersion": 2,
            "mediaType": "application/vnd.oci.image.manifest.v1+json",
            "config": {
                "mediaType": "application/vnd.oci.image.config.v1+json",
                "digest": "sha256:" + "c" * 64,
                "size": 123,
            },
            "layers": [{
                "mediaType": "application/vnd.oci.image.layer.v1.tar+gzip",
                "digest": "sha256:" + "d" * 64,
                "size": 456,
            }],
        },
        "sbom": {"bomFormat": "CycloneDX", "specVersion": "1.6", "components": []},
    }


def test_verifies_slsa_intoto_oci_and_sbom_with_limitations() -> None:
    result = verify_provenance(
        _artifact(), _document(), expected_builder="https://builder.invalid/fixture"
    )
    assert result.status == "verified_with_limitations"
    assert "subject_digest" in result.verified_claims
    assert "oci_layer_descriptors" in result.verified_claims
    assert "cyclonedx" in result.formats
    assert verify_result(result, FixtureProvider())


def test_signed_fixture_can_be_fully_verified() -> None:
    provider = FixtureProvider()
    document = _document()
    document["signature"] = provider.sign(document)
    result = verify_provenance(_artifact(), document, provider=provider)
    assert result.status == "verified"
    assert "provenance_signature" in result.verified_claims


def test_subject_substitution_fails() -> None:
    document = _document()
    document["subject"] = [{"digest": {"sha256": "e" * 64}}]
    result = verify_provenance(_artifact(), document)
    assert result.status == "verification_failed"
    assert "subject_digest" in result.failed_claims


def test_unknown_predicate_is_limited_not_trusted() -> None:
    document = _document()
    document["predicateType"] = "https://example.invalid/predicate/unknown"
    result = verify_provenance(_artifact(), document)
    assert "unknown_predicate_not_appraised" in result.limitations
    assert "slsa_provenance_v1" not in result.formats


def test_provenance_cli_fixture() -> None:
    result = CliRunner().invoke(app, [
        "attestation", "provenance", "verify",
        "--artifact", "fixtures/attestation/artifacts/agent-image.json",
        "--provenance", "fixtures/attestation/provenance/slsa.json",
    ])
    assert result.exit_code == 0
    assert "verified_with_limitations" in result.stdout
