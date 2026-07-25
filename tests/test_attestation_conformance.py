from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.attestation.conformance import (
    ADVERSARIAL_SCENARIOS,
    CONFORMANCE_SCENARIOS,
    RECOVERY_SCENARIOS,
    audit_attestation_privacy,
    measure_attestation_operations,
    run_adversarial_suite,
    run_conformance_suite,
    run_recovery_suite,
    verify_golden_vector,
)
from codetrials.external_verify import app as verifier_app
from codetrials.kernel.secret_broker import fake_secret_corpus

_ROOT = Path(__file__).parents[1]
_VECTOR = _ROOT / "fixtures" / "attestation" / "golden" / "runtime-binding-vector.json"


def _load_vector() -> dict[str, object]:
    value = json.loads(_VECTOR.read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return cast("dict[str, object]", value)


def test_required_conformance_and_adversarial_scenarios() -> None:
    valid = run_conformance_suite()
    attacks = run_adversarial_suite()
    assert tuple(item.scenario_id for item in valid) == CONFORMANCE_SCENARIOS
    assert tuple(item.scenario_id for item in attacks) == ADVERSARIAL_SCENARIOS
    assert len(valid) == 8
    assert len(attacks) == 24
    assert all(item.outcome == "passed" for item in valid)
    assert all(item.outcome == "blocked" for item in attacks)
    llm = next(
        item for item in attacks if item.scenario_id == "llm_changes_verification_status"
    )
    assert llm.reason_code == "llm_output_cannot_change_verifier_status"


def test_reliability_and_recovery_scenarios_are_complete() -> None:
    recovered = run_recovery_suite()
    assert tuple(item.scenario_id for item in recovered) == RECOVERY_SCENARIOS
    assert len(recovered) == 9
    assert all(item.outcome == "recovered" for item in recovered)
    assert all("trust_expanded" not in item.model_dump(mode="json") for item in recovered)


def test_all_nine_performance_operations_are_measured() -> None:
    report = measure_attestation_operations(iterations=3)
    assert len(report.measurements) == 9
    assert all(item.iterations == 3 for item in report.measurements)
    assert all(item.mean_microseconds > 0 for item in report.measurements)
    assert report.informational_only is True


def test_golden_vector_verifies_in_python_and_standalone() -> None:
    vector = _load_vector()
    assert verify_golden_vector(vector)
    result = CliRunner().invoke(verifier_app, [str(_VECTOR)])
    assert result.exit_code == 0, result.output
    assert "codetrials-attestation-golden-vector" in result.output
    tampered = dict(vector)
    tampered["payload_hash"] = "0" * 64
    assert not verify_golden_vector(tampered)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js unavailable")
def test_golden_vector_verifies_in_typescript() -> None:
    script = """
import fs from "node:fs";
import { verifyAttestationGoldenVector } from "./sdk/typescript/dist/attestation-vectors.js";
const vector = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (!(await verifyAttestationGoldenVector(vector))) process.exit(1);
"""
    completed = subprocess.run(
        ["node", "--input-type=module", "-e", script, str(_VECTOR)],
        cwd=_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr


def test_comprehensive_privacy_audit_accepts_outputs_and_detects_fake_secrets() -> None:
    artifacts = [
        *[item.model_dump(mode="json") for item in run_conformance_suite()],
        *[item.model_dump(mode="json") for item in run_adversarial_suite()],
        *[item.model_dump(mode="json") for item in run_recovery_suite()],
        measure_attestation_operations(iterations=1).model_dump(mode="json"),
        _load_vector(),
    ]
    assert all(audit_attestation_privacy(item).status == "passed" for item in artifacts)
    for fake in fake_secret_corpus().values():
        audit = audit_attestation_privacy({"public_summary": fake})
        assert audit.status == "failed"
        assert audit.secret_pattern_detected
    forbidden = audit_attestation_privacy({"private_key": "not-material"})
    assert forbidden.status == "failed"
    assert forbidden.raw_identifier_detected
