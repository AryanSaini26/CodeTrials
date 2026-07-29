from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.external_verify import app as verifier_app
from codetrials.twin.assurance import (
    ADVERSARIAL_SCENARIOS,
    CONFORMANCE_SCENARIOS,
    PERFORMANCE_OPERATIONS,
    RECOVERY_SCENARIOS,
    RegressionBindings,
    audit_twin_artifacts,
    build_github_check,
    check_verification_regression,
    golden_vector,
    measure_twin_operations,
    run_adversarial_suite,
    run_conformance_suite,
    run_recovery_suite,
    verify_golden_vector,
)

ROOT = Path(__file__).parents[1]
VECTOR = ROOT / "fixtures/twin/golden/operational-twin-vector.json"


def bindings(**updates: object) -> RegressionBindings:
    data: dict[str, object] = {
        "transaction_plan_hash": "plan",
        "participant_contract_hashes": ("participant",),
        "property_hashes": ("property",),
        "policy_hash": "policy",
        "model_hash": "model",
        "runtime_evidence_hashes": ("evidence",),
    }
    data.update(updates)
    return RegressionBindings.model_validate(data)


def load_vector() -> dict[str, object]:
    payload: object = json.loads(VECTOR.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    return cast("dict[str, object]", payload)


def test_regression_triggers_and_ci_artifact_are_complete() -> None:
    changed = check_verification_regression(
        bindings(),
        bindings(
            transaction_plan_hash="new-plan",
            participant_contract_hashes=("new-participant",),
            property_hashes=("new-property",),
            policy_hash="new-policy",
            model_hash="new-model",
            runtime_evidence_hashes=("new-evidence",),
        ),
    )
    assert changed.rerun_required is True
    assert changed.changed_categories == (
        "transaction_plan",
        "participant_contract",
        "property",
        "policy",
        "model",
        "runtime_evidence",
    )
    check = build_github_check(
        verification_status="counterexample_found",
        property_results={"authorization": "failed"},
        bounds={"agents": 2},
        counterexample_summary="authority category expanded",
        envelope_hash="envelope-hash",
        required_action="review_counterexample",
    )
    assert check.conclusion == "failure"
    assert check.github_payload()["output"]
    workflow = (ROOT / ".github/workflows/twin-verification.yml").read_text(
        encoding="utf-8"
    )
    assert "contents: read" in workflow
    assert "checks: write" in workflow
    assert "if: always()" in workflow


def test_required_scenario_and_recovery_catalogs_fail_closed() -> None:
    conformance = run_conformance_suite()
    adversarial = run_adversarial_suite()
    recovery = run_recovery_suite()
    assert tuple(item.scenario_id for item in conformance) == CONFORMANCE_SCENARIOS
    assert tuple(item.scenario_id for item in adversarial) == ADVERSARIAL_SCENARIOS
    assert tuple(item.scenario_id for item in recovery) == RECOVERY_SCENARIOS
    assert len(conformance) == 12
    assert len(adversarial) == 12
    assert all(item.outcome == "passed" and item.fail_closed for item in conformance)
    assert all(item.outcome == "blocked" and item.fail_closed for item in adversarial)
    assert all(
        item.outcome == "recovered_fail_closed" and not item.trust_expanded
        for item in recovery
    )


def test_performance_and_comprehensive_privacy_audit() -> None:
    operations = {name: (lambda: 1) for name in PERFORMANCE_OPERATIONS}
    report = measure_twin_operations(operations, iterations=2)
    assert tuple(item.operation for item in report.measurements) == PERFORMANCE_OPERATIONS
    assert all(item.mean_microseconds > 0 for item in report.measurements)
    artifacts = (
        *[item.model_dump(mode="json") for item in run_conformance_suite()],
        *[item.model_dump(mode="json") for item in run_adversarial_suite()],
        *[item.model_dump(mode="json") for item in run_recovery_suite()],
        report.model_dump(mode="json"),
        load_vector(),
    )
    assert audit_twin_artifacts(artifacts).status == "passed"
    failed = audit_twin_artifacts(
        ({"private_key": "not-key-material"}, {"summary": "sk-" + "a" * 48})
    )
    assert failed.status == "failed"
    assert failed.violating_indices == (0, 1)


def test_golden_vector_python_and_standalone() -> None:
    vector = load_vector()
    assert vector == golden_vector()
    assert verify_golden_vector(vector) is True
    result = CliRunner().invoke(verifier_app, [str(VECTOR)])
    assert result.exit_code == 0, result.output
    assert "codetrials-twin-golden-vector" in result.output
    tampered = dict(vector)
    tampered["canonical_hash"] = "0" * 64
    assert verify_golden_vector(tampered) is False


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js unavailable")
def test_golden_vector_typescript() -> None:
    script = """
import fs from "node:fs";
import { verifyTwinGoldenVector } from "./sdk/typescript/dist/twin-vectors.js";
const vector = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (!(await verifyTwinGoldenVector(vector))) process.exit(1);
"""
    completed = subprocess.run(
        ["node", "--input-type=module", "-e", script, str(VECTOR)],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
