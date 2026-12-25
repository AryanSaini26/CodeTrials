# pyright: reportMissingParameterType=false, reportUnknownParameterType=false
# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false, reportArgumentType=false
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.exchange.common import hash_obj
from codetrials.external_verify import app as verifier_app
from codetrials.twin.api import TWIN_API_AREAS, create_twin_api
from codetrials.twin.backends.base import BackendResult
from codetrials.twin.calibration import (
    build_calibration_record,
    calibrate_observations,
)
from codetrials.twin.commercial import recommended_verification_pilot
from codetrials.twin.conformance import (
    ModelTraceContract,
    RuntimeTraceProjection,
    build_conformance_record,
    check_trace_conformance,
)
from codetrials.twin.demo import demo_counterexample
from codetrials.twin.envelope import (
    OperationalEnvelopeBuildRequest,
    VerificationBackendBinding,
    build_operational_envelope,
)
from codetrials.twin.imports.models import DraftTransition, ModelImportDraft
from codetrials.twin.ir import compile_import_draft
from codetrials.twin.models import VerificationStatus
from codetrials.twin.pilot import twin_pilot_appliance
from codetrials.twin.properties.templates import install_profile
from codetrials.twin.readiness import (
    commercial_state,
    overall_status,
    twin_readiness,
)
from codetrials.twin.sdk import TwinClient
from codetrials.twin.verifier import verify_twin_payload

ROOT = Path(__file__).parents[1]


def _model():
    draft = ModelImportDraft(
        import_type="transaction",
        artifact_hash="artifact-hash",
        transitions=(
            DraftTransition(
                transition_category="deploy",
                participant_category="release-agent",
                resource_category="deployment",
                effect_category="deployed",
            ),
        ),
    )
    return compile_import_draft(draft)


def _portable_artifacts() -> tuple[dict[str, object], ...]:
    model = _model()
    bundle = install_profile("safe-software-release")
    backend = BackendResult(
        backend="native",
        available=True,
        verification_status=VerificationStatus.STATE_SPACE_EXHAUSTED,
        completeness="exhausted",
        assumptions=(),
        bound=25,
    )
    envelope = build_operational_envelope(
        OperationalEnvelopeBuildRequest(
            model_hash=model.digest(),
            snapshot_category="fixture",
            snapshot_hash="snapshot-hash",
            property_hashes=("property-hash",),
            bounds={"depth": 25},
            transaction_plan_hash="plan-hash",
            participant_contract_hashes=("participant-hash",),
            authority_hash="authority-hash",
            policy_hash="policy-hash",
            verification_backends=(
                VerificationBackendBinding(
                    backend="native",
                    result_hash=hash_obj(backend.model_dump(mode="json")),
                    verification_status="state_space_exhausted",
                    completeness="exhausted",
                    bound=25,
                ),
            ),
            issued_at="2026-07-28T12:00:00Z",
            expires_at="2099-01-01T00:00:00Z",
        )
    )
    projection = RuntimeTraceProjection(
        transaction_hash="transaction-hash",
        plan_hash="plan-hash",
        events=(),
        source_categories=("transaction_journal",),
    )
    conformance = check_trace_conformance(
        projection,
        ModelTraceContract(
            model_hash=model.digest(),
            plan_hash="plan-hash",
            transitions=(),
        ),
    )
    conformance_record = build_conformance_record(
        conformance,
        envelope_hash=envelope.envelope_hash,
        evaluated_at="2026-07-28T12:00:00Z",
    )
    calibration = build_calibration_record(
        calibrate_observations((projection,)),
        model_hash=model.digest(),
        observed_at="2026-07-28T12:00:00Z",
    )
    return (
        model.model_dump(mode="json"),
        bundle.properties[0].model_dump(mode="json"),
        demo_counterexample().model_dump(mode="json"),
        backend.model_dump(mode="json"),
        envelope.model_dump(mode="json"),
        conformance_record.model_dump(mode="json"),
        calibration.model_dump(mode="json"),
    )


def test_api_python_sdk_and_dashboard_registration() -> None:
    api = TestClient(create_twin_api(ROOT, token="fixture-token"))
    assert api.get("/api/twin/v1").status_code == 401
    headers = {"Authorization": "Bearer fixture-token"}
    index = api.get("/api/twin/v1", headers=headers)
    assert index.status_code == 200
    assert tuple(index.json()["areas"]) == TWIN_API_AREAS
    assert api.get("/api/twin/v1/not-real", headers=headers).status_code == 404
    verification = api.post(
        "/api/twin/v1/properties",
        headers=headers,
        json=_portable_artifacts()[1],
    )
    assert verification.status_code == 200
    assert verification.json()["verification"]["ok"] is True

    client = TwinClient(ROOT)
    assert tuple(client.areas()) == TWIN_API_AREAS
    assert client.area("models")["mode"] == "offline_first"
    assert client.verify(_portable_artifacts()[0])["ok"] is True
    assert len(client.pilot_appliance()["components"]) == 10

    dashboard_source = (ROOT / "compat/codetrials/dashboard/app.py").read_text(
        encoding="utf-8"
    )
    assert "register_twin_api(app, root)" in dashboard_source


def test_standalone_twin_verifier_supports_all_required_artifacts(
    tmp_path: Path,
) -> None:
    expected = (
        "operational_twin_model",
        "property_specification",
        "counterexample_record",
        "backend_verification_result",
        "verified_operational_envelope",
        "twin_conformance_record",
        "twin_calibration_record",
    )
    results = tuple(verify_twin_payload(payload) for payload in _portable_artifacts())
    assert tuple(result.artifact_type for result in results) == expected
    assert all(result.ok for result in results)
    for index, payload in enumerate(_portable_artifacts()):
        path = tmp_path / f"portable-{index}.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = CliRunner().invoke(verifier_app, [str(path)])
        assert result.exit_code == 0, result.output


def test_frontend_sdk_pilot_offer_and_readiness_surface() -> None:
    routes = (
        "model",
        "state",
        "participants",
        "properties",
        "exploration",
        "backends",
        "counterexample",
        "guards",
        "envelope",
        "gate",
        "conformance",
        "calibration",
    )
    assert all((ROOT / f"frontend/app/twin/{route}/page.tsx").is_file() for route in routes)
    typescript = (ROOT / "sdk/typescript/src/twin.ts").read_text(encoding="utf-8")
    assert all(f'"{area}"' in typescript for area in TWIN_API_AREAS)
    appliance = twin_pilot_appliance()
    assert len(appliance["components"]) == 10
    assert appliance["external_mutations"] == "disabled_by_default"
    offer = recommended_verification_pilot()
    assert offer.status == "offer_only_no_customer_or_revenue_claim"
    assert len(offer.required_evidence) == 6

    checks = twin_readiness(ROOT)
    assert len([check for check in checks if check.required]) == 43
    assert all(check.status == "ok" for check in checks if check.required)
    assert overall_status(ROOT, checks) == "fixture_research"
    assert commercial_state({
        "commercial_validation_failed": True,
        "pilot_completed": False,
        "annual_purchase_decision": False,
        "reference_permission": False,
        "second_qualified_workflow": False,
        "annual_proposal": False,
        "pilot_started": False,
        "signed_pilot_scope": False,
        "payment_commitment": False,
        "qualified_workflow": False,
        "qualified_enterprise": False,
        "reviewed_model": False,
        "reviewed_properties": False,
        "agent_vendor_interviews": 0,
        "enterprise_platform_or_reliability_interviews": 0,
        "formal_methods_expert_interviews": 0,
    }) == "commercial_validation_failed"


def test_complete_twin_cli_workflow(tmp_path: Path, monkeypatch) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "config", "user.name", "Fixture"],
        cwd=tmp_path,
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "fixture@example.invalid"],
        cwd=tmp_path,
        check=True,
    )
    (tmp_path / "README.md").write_text("fixture\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-m", "fixture"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)

    commands = (
        ("twin", "init"),
        ("twin", "doctor"),
        (
            "twin",
            "model",
            "import-transaction",
            "--plan",
            str(ROOT / "fixtures/twin/transactions/software-release-plan.json"),
        ),
        (
            "twin",
            "state",
            "snapshot",
            "--from",
            str(ROOT / "fixtures/twin/state/release-environment.json"),
        ),
        ("twin", "model", "compile"),
        (
            "twin",
            "property",
            "install",
            "--profile",
            "safe-software-release",
        ),
        ("twin", "model", "review", "--confirm"),
        ("twin", "property", "review", "--confirm"),
        ("twin", "check", "--backend", "native"),
        ("twin", "check", "--backend", "apalache", "--bound", "25"),
        (
            "twin",
            "simulate",
            "--scenario",
            "concurrent-release-and-rollback",
            "--runs",
            "10",
        ),
        (
            "twin",
            "demo",
            "run",
            "--scenario",
            "concurrent-agents-violate-release-invariant",
        ),
        ("twin", "counterexample", "minimize"),
        ("twin", "counterexample", "explain"),
        ("twin", "guards", "synthesize"),
        ("twin", "plan", "patch-preview"),
        ("twin", "envelope", "build"),
        ("twin", "envelope", "verify"),
        ("twin", "gate", "evaluate"),
        (
            "twin",
            "trace",
            "ingest",
            "--from",
            str(ROOT / "fixtures/twin/traces/release-execution.json"),
        ),
        ("twin", "conformance", "check"),
        ("twin", "calibrate"),
        ("twin", "privacy-check"),
        ("twin-conformance", "run", "all"),
    )
    runner = CliRunner()
    for command in commands:
        result = runner.invoke(app, list(command))
        assert result.exit_code == 0, f"{command}: {result.output}\n{result.exception}"
    counterexample = json.loads(
        (
            tmp_path / ".codetrials/twin/latest/counterexample.json"
        ).read_text(encoding="utf-8")
    )
    assert counterexample["violated_property_id"] == (
        "property-release-rollback-requires-lease"
    )


def test_v5_readiness_cli_and_release_docs(monkeypatch) -> None:
    monkeypatch.chdir(ROOT)
    result = CliRunner().invoke(app, ["v5.0", "readiness"])
    assert result.exit_code == 0, result.output
    assert "fixture_research" in result.output
    for relative in (
        "docs/v5.0/api-and-sdk.md",
        "docs/v5.0/pilot-guide.md",
        "docs/v5.0/release-notes.md",
    ):
        assert (ROOT / relative).is_file()
