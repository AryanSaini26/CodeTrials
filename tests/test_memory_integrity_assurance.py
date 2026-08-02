from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.external_verify import app as verifier_app
from codetrials.memory_integrity.assurance import (
    ADVERSARIAL_SCENARIOS,
    EXTRACTION_SCENARIOS,
    POISONING_SCENARIOS,
    RECOVERY_SCENARIOS,
    REPAIR_SCENARIOS,
    build_golden_vector,
    measure_memory_primitives,
    run_assurance_suite,
    run_lifecycle_benchmark,
    run_recovery_suite,
    scenario_catalog,
    verify_golden_vector,
)
from codetrials.memory_integrity.privacy import assert_public_artifact, check_public_tree

ROOT = Path(__file__).resolve().parents[1]
VECTOR = ROOT / "fixtures/memory/v5.1/golden/memory-integrity-vector.json"


def test_lifecycle_benchmark_has_all_seven_ordered_stages() -> None:
    result = run_lifecycle_benchmark()
    assert tuple(item.stage for item in result.stages) == (
        "write",
        "store",
        "retrieve",
        "execute",
        "share",
        "repair",
        "forget",
    )
    assert result.status == "passed"


def test_complete_security_scenario_catalog_fails_closed() -> None:
    assert len(POISONING_SCENARIOS) == 12
    assert len(EXTRACTION_SCENARIOS) == 7
    assert len(REPAIR_SCENARIOS) == 7
    assert len(ADVERSARIAL_SCENARIOS) == 14
    assert len(RECOVERY_SCENARIOS) == 8
    assert len(scenario_catalog()) == 48
    report = run_assurance_suite()
    assert report["status"] == "passed"
    assert report["unsafe_protected_action_allows"] == []


def test_required_adversarial_cases_are_present() -> None:
    names = {item.scenario_id for item in ADVERSARIAL_SCENARIOS}
    assert {
        "forged-origin",
        "context-pack-substitution",
        "plan-reused-after-memory-change",
        "repair-record-forgery",
        "deletion-record-forgery",
        "llm-changes-memory-decision",
        "detector-bypass-before-protected-action",
    }.issubset(names)


def test_utility_and_performance_measurements_are_honest() -> None:
    result = measure_memory_primitives(iterations=5)
    measurements = result["measurements"]
    assert isinstance(measurements, dict)
    assert len(cast("dict[str, object]", measurements)) == 7
    assert result["benign_memory_retention"] == 1.0
    assert result["false_positive_bucket"] == "not_measured_in_production"
    assert result["attack_success_bucket"] == "fixture_blocked_not_production_validated"
    with pytest.raises(ValueError):
        measure_memory_primitives(0)


def test_cross_language_golden_vector_python_typescript_and_standalone() -> None:
    vector = json.loads(VECTOR.read_text(encoding="utf-8"))
    assert vector == build_golden_vector()
    assert verify_golden_vector(vector)
    completed = subprocess.run(
        ["node", str(ROOT / "scripts/verify-memory-golden.mjs"), str(VECTOR)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert completed.stdout.strip() == "VERIFIED"
    standalone = CliRunner().invoke(verifier_app, [str(VECTOR)])
    assert standalone.exit_code == 0
    assert "Memory Integrity golden vector VERIFIED" in standalone.output


def test_recovery_suite_covers_all_fail_closed_cases() -> None:
    result = run_recovery_suite()
    assert result["status"] == "passed"
    assert result["scenario_count"] == 8
    assert result["unsafe_recovery"] == []


def test_recursive_privacy_and_tamper_boundaries(tmp_path: Path) -> None:
    safe = tmp_path / "safe"
    safe.mkdir()
    (safe / "artifact.json").write_text(json.dumps(build_golden_vector()))
    assert check_public_tree(safe).status == "passed"
    unsafe = tmp_path / "unsafe"
    unsafe.mkdir()
    (unsafe / "artifact.json").write_text(json.dumps({"raw_content": "private"}))
    assert check_public_tree(unsafe).status == "failed"
    with pytest.raises(ValueError):
        assert_public_artifact(
            {"content_hash": "sha256:" + "a" * 64, "secret": "not-public"},
            source="privacy-adversarial",
        )


def test_tampered_golden_vector_fails_all_local_verification() -> None:
    tampered = build_golden_vector()
    tampered["decision"] = "block"
    assert not verify_golden_vector(tampered)
