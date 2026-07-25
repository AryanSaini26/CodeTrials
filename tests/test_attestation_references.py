from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from codetrials.attestation.manifests import (
    RuntimeManifestInput,
    RuntimeReferenceManifest,
    build_runtime_manifest,
)
from codetrials.attestation.manifests.runtime import ModelIdentity, ToolBundleIdentity
from codetrials.attestation.references import (
    Endorsement,
    EndorsementBundle,
    ReferenceValue,
    TrustedReferenceRegistry,
    appraise_references,
    build_reference_values,
    detect_reference_conflicts,
    export_corim_projection,
    import_corim_projection,
    verify_reference_appraisal,
)
from codetrials.cli import app
from codetrials.exchange.signing import FixtureProvider


def _manifest() -> RuntimeReferenceManifest:
    return build_runtime_manifest(RuntimeManifestInput(
        agent_identity_hash="sha256:" + "1" * 64,
        artifact_digest="sha256:" + "2" * 64,
        model=ModelIdentity(
            provider_category="fixture", family_category="coding",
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
        expected_platform="fixture-vm",
        expected_tee="fixture-tee",
        minimum_tcb="current",
        valid_from="2026-01-01T00:00:00Z",
        valid_until="2026-01-01T01:00:00Z",
    ))


def test_reference_set_and_signed_appraisal_are_explicitly_trusted() -> None:
    manifest = _manifest()
    references = build_reference_values(manifest)
    endorsement = Endorsement(
        endorsement_id="endorsement-fixture",
        endorser_category="enterprise_owner",
        endorser_hash="sha256:" + "a" * 64,
        subject_hash=references.manifest_hash,
        claim_categories=["approved_measurements"],
        version=1,
        valid_from=manifest.valid_from,
        valid_until=manifest.valid_until,
    )
    endorsements = EndorsementBundle(bundle_id="endorsements-fixture", endorsements=[endorsement])
    registry = TrustedReferenceRegistry(
        registry_id="registry-fixture",
        trusted_set_ids=[references.set_id],
        trusted_endorser_hashes=[endorsement.endorser_hash],
    )
    provider = FixtureProvider()
    appraisal = appraise_references(references, endorsements, registry, provider)
    assert appraisal.status == "trusted"
    assert verify_reference_appraisal(appraisal, provider)


def test_unlisted_registry_never_expands_trust() -> None:
    references = build_reference_values(_manifest())
    appraisal = appraise_references(
        references,
        EndorsementBundle(bundle_id="none", endorsements=[]),
        TrustedReferenceRegistry(registry_id="empty"),
    )
    assert appraisal.status == "untrusted"


def test_conflicting_active_measurements_are_detected() -> None:
    references = build_reference_values(_manifest())
    references.values.append(
        ReferenceValue(
            reference_id="conflict",
            component_type=references.values[0].component_type,
            digest="sha256:" + "f" * 64,
            version=2,
            valid_from="2026-01-01T00:00:00Z",
            valid_until="2026-01-01T01:00:00Z",
            issuer_hash="sha256:" + "0" * 64,
        )
    )
    assert detect_reference_conflicts(
        references, EndorsementBundle(bundle_id="none", endorsements=[])
    )


def test_corim_projection_is_experimental_and_round_trips() -> None:
    references = build_reference_values(_manifest())
    projection = export_corim_projection(references)
    assert projection["experimental"] is True
    imported = import_corim_projection(projection)
    assert len(imported) == len(references.values)


def test_reference_values_cli_builds_from_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / "runtime-manifest.json"
    manifest_path.write_text(
        json.dumps(_manifest().model_dump(mode="json")),
        encoding="utf-8",
    )
    result = CliRunner().invoke(
        app,
        [
            "attestation",
            "references",
            "build",
            "--manifest",
            str(manifest_path),
        ],
    )
    assert result.exit_code == 0
    assert '"set_id"' in result.stdout
