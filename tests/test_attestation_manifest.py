from __future__ import annotations

from typer.testing import CliRunner

from codetrials.attestation.manifests import (
    RuntimeManifestInput,
    build_runtime_manifest,
    compare_runtime_manifests,
    verify_runtime_manifest,
)
from codetrials.attestation.manifests.runtime import ModelIdentity, ToolBundleIdentity
from codetrials.cli import app
from codetrials.exchange.signing import FixtureProvider


def _input(**updates: object) -> RuntimeManifestInput:
    values: dict[str, object] = {
        "agent_identity_hash": "sha256:" + "1" * 64,
        "artifact_digest": "sha256:" + "2" * 64,
        "model": ModelIdentity(
            provider_category="fixture", family_category="coding",
            artifact_digest="sha256:" + "3" * 64,
            runtime_engine_digest="sha256:" + "4" * 64,
        ),
        "tools": ToolBundleIdentity(
            descriptor_hashes=["sha256:" + "5" * 64],
            allowed_categories=["source_control"], permission_profile="least_privilege",
        ),
        "configuration": {"mode": "strict", "secret": "must-not-affect-digest"},
        "policy": {"profile": "enterprise", "token": "excluded"},
        "dependency_manifest_digest": "sha256:" + "6" * 64,
        "passport_hash": "sha256:" + "7" * 64,
        "agent_card_hash": "sha256:" + "8" * 64,
        "authority_hash": "sha256:" + "9" * 64,
        "expected_platform": "confidential-vm",
        "expected_tee": "fixture-tee",
        "minimum_tcb": "fixture-current",
        "valid_from": "2026-01-01T00:00:00Z",
        "valid_until": "2026-01-01T01:00:00Z",
    }
    values.update(updates)
    return RuntimeManifestInput.model_validate(values)


def test_manifest_is_deterministic_signed_and_secret_independent() -> None:
    provider = FixtureProvider()
    first = build_runtime_manifest(_input(), provider)
    second = build_runtime_manifest(
        _input(configuration={"mode": "strict", "secret": "different"}), provider
    )
    assert first.configuration_digest == second.configuration_digest
    assert first.runtime_id == second.runtime_id
    assert verify_runtime_manifest(first, provider)


def test_manifest_comparison_reports_component_changes() -> None:
    expected = build_runtime_manifest(_input())
    observed = build_runtime_manifest(_input(artifact_digest="sha256:" + "a" * 64))
    comparison = compare_runtime_manifests(expected, observed)
    assert comparison["status"] == "mismatch"
    assert comparison["changes"] == ["image_change"]


def test_tampered_manifest_signature_fails() -> None:
    provider = FixtureProvider()
    manifest = build_runtime_manifest(_input(), provider)
    changed = manifest.model_copy(update={"authority_hash": "sha256:" + "b" * 64})
    assert not verify_runtime_manifest(changed, provider)


def test_manifest_cli_builds_fixture() -> None:
    result = CliRunner().invoke(app, [
        "attestation", "manifest", "build",
        "--artifact", "fixtures/attestation/artifacts/agent-image.json",
        "--model", "fixtures/attestation/models/model.json",
        "--tools", "fixtures/attestation/tools/tool-bundle.json",
        "--config", "fixtures/attestation/config/runtime.json",
        "--policy", "fixtures/attestation/policies/runtime.yaml",
    ])
    assert result.exit_code == 0
    assert "configuration_digest" in result.stdout
