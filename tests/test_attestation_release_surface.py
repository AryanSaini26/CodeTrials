# pyright: reportUnknownArgumentType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from codetrials.attestation.api import ATTESTATION_API_AREAS, create_attestation_api
from codetrials.attestation.appraisal import RuntimeAttestationResult
from codetrials.attestation.commercial import (
    attestation_frontend_routes,
    recommended_attested_runtime_pilot,
)
from codetrials.attestation.manifests import (
    RuntimeManifestInput,
    build_runtime_manifest,
)
from codetrials.attestation.manifests.runtime import ModelIdentity, ToolBundleIdentity
from codetrials.attestation.privacy import assert_public_artifact
from codetrials.attestation.readiness import (
    attestation_readiness,
    commercial_state,
    overall_status,
)
from codetrials.attestation.sdk import AttestationClient
from codetrials.attestation.verifier import verify_attestation_payload
from codetrials.cli import app
from codetrials.exchange.signing import FixtureProvider

ROOT = Path(__file__).parents[1]


def _manifest():  # type: ignore[no-untyped-def]
    return build_runtime_manifest(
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


def _result() -> RuntimeAttestationResult:
    signer = FixtureProvider()
    unsigned = RuntimeAttestationResult(
        result_id="runtime-result",
        evidence_hash="sha256:" + "a" * 64,
        policy_hash="sha256:" + "b" * 64,
        reference_set_hash="sha256:" + "c" * 64,
        status="verified",
        verified_claims=["signature_verified"],
        failed_claims=[],
        missing_evidence=[],
        trusted_endorsements=[],
        reference_values=[],
        limitations=["fixture_only"],
        required_next_action="issue_attested_workload_identity",
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def test_attestation_api_exposes_all_release_areas_and_verifies() -> None:
    client = TestClient(create_attestation_api(ROOT))
    index = client.get("/api/attestation/v1")
    assert index.status_code == 200
    assert index.json()["areas"] == list(ATTESTATION_API_AREAS)
    assert len(client.get("/api/attestation/v1/provider-status").json()["providers"]) == 9
    response = client.post(
        "/api/attestation/v1/verification",
        json=_manifest().model_dump(mode="json"),
    )
    assert response.status_code == 200
    assert response.json()["result"]["ok"] is True
    assert client.get("/api/attestation/v1/not-real").status_code == 404


def test_python_sdk_and_standalone_dispatch_share_semantics() -> None:
    payload = _result().model_dump(mode="json")
    direct = verify_attestation_payload(payload)
    sdk = AttestationClient(ROOT)
    assert direct is not None and direct.ok
    assert sdk.verify(payload)["artifact_type"] == direct.artifact_type
    assert sdk.areas() == list(ATTESTATION_API_AREAS)
    assert sdk.area("evidence")["mode"] == "offline_first"
    assert len(sdk.provider_status()) == 3


def test_verifier_rejects_tampered_native_artifact() -> None:
    payload = _manifest().model_dump(mode="json")
    payload["authority_hash"] = "sha256:" + "f" * 64
    result = verify_attestation_payload(payload)
    assert result is not None
    assert not result.ok


def test_commercial_state_never_advances_from_technical_results() -> None:
    empty = {
        "vendor_interviews": 0,
        "enterprise_security_interviews": 0,
        "confidential_computing_partner_interviews": 0,
        "qualified_vendor": False,
        "qualified_enterprise": False,
        "qualified_attestation_environment": False,
        "signed_pilot_scope": False,
        "payment_commitment": False,
        "pilot_started": False,
        "pilot_completed": False,
        "annual_proposal": False,
        "annual_decision": False,
        "reference_permission": False,
        "second_qualified_opportunity": False,
        "commercial_validation_failed": False,
    }
    assert commercial_state(empty) == "fixture_research"
    interviews = {
        **empty,
        "vendor_interviews": 5,
        "enterprise_security_interviews": 5,
        "confidential_computing_partner_interviews": 3,
    }
    assert commercial_state(interviews) == "attested_runtime_offer_ready"
    assert commercial_state({**interviews, "commercial_validation_failed": True}) == (
        "commercial_validation_failed"
    )


def test_v48_readiness_and_commercial_package_are_source_free() -> None:
    checks = attestation_readiness(ROOT)
    assert all(check.status != "fail" for check in checks)
    assert overall_status(ROOT, checks) == "fixture_research"
    offer = recommended_attested_runtime_pilot().model_dump(mode="json")
    assert offer["commercial_status"] == "offer_only_no_customer_or_revenue_claim"
    assert len(offer["technical_scope"]) == 9
    assert len(attestation_frontend_routes()) == 10
    assert_public_artifact(offer, source="pilot-offer.json")


def test_cli_release_surfaces() -> None:
    runner = CliRunner()
    conformance = runner.invoke(app, ["attestation-conformance", "run", "all"])
    assert conformance.exit_code == 0
    assert '"failed": 0' in conformance.stdout
    readiness = runner.invoke(app, ["v4.8", "readiness"])
    assert readiness.exit_code == 0
    assert "fixture_research" in readiness.stdout


def test_typescript_and_frontend_release_files() -> None:
    source = (ROOT / "sdk/typescript/src/attestation.ts").read_text(encoding="utf-8")
    assert "class AttestationClient" in source
    assert "verifyGoldenFixture" in source
    index = (ROOT / "sdk/typescript/src/index.ts").read_text(encoding="utf-8")
    assert 'export * from "./attestation.js";' in index
    for route in attestation_frontend_routes():
        page = ROOT / "frontend/app" / route.removeprefix("/") / "page.tsx"
        assert page.is_file()
