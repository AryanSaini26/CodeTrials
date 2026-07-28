from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.transactions.chaos import (
    ADVERSARIAL_SCENARIOS,
    CHAOS_SCENARIOS,
    ChaosFault,
    ChaosInjector,
    run_all_scenarios,
)
from codetrials.transactions.conformance import (
    CONFORMANCE_SUITES,
    run_conformance_suites,
)
from codetrials.transactions.conformance.golden import (
    golden_vector,
    verify_golden_vector,
)
from codetrials.transactions.conformance.performance import (
    OPERATIONS,
    measure_transaction_primitives,
)
from codetrials.transactions.conformance.privacy import privacy_conformance
from codetrials.transactions.conformance.recovery import recovery_conformance


def test_all_fault_points_can_be_injected() -> None:
    points = {
        "before_request",
        "during_request",
        "after_effect_before_response",
        "after_response_before_journal",
        "during_prepare",
        "during_commit",
        "during_compensation",
        "during_approval",
        "during_lease_renewal",
        "during_reconciliation",
    }
    injector = ChaosInjector(points)  # type: ignore[arg-type]
    for point in points:
        with pytest.raises(ChaosFault):
            injector.inject(point)  # type: ignore[arg-type]
    assert set(injector.triggered) == points


def test_required_chaos_adversarial_and_conformance_catalogs_pass() -> None:
    assert len(CHAOS_SCENARIOS) == 14
    assert len(ADVERSARIAL_SCENARIOS) == 11
    assert run_all_scenarios()["status"] == "passed"
    assert len(CONFORMANCE_SUITES) == 9
    assert run_conformance_suites()["status"] == "passed"
    assert recovery_conformance()["status"] == "passed"


def test_cross_language_vector_and_standalone_verifier() -> None:
    root = Path(__file__).parents[1]
    fixture = root / "fixtures/v4.9/transaction-golden.json"
    vector = json.loads(fixture.read_text(encoding="utf-8"))
    assert vector == golden_vector()
    assert all(verify_golden_vector(vector).values())
    result = subprocess.run(
        [sys.executable, str(root / "tools/verify_transaction_vector.py"), str(fixture)],
        check=False,
    )
    assert result.returncode == 0
    assert (root / "sdk/typescript/src/transactions-golden.ts").is_file()


def test_performance_and_privacy_conformance() -> None:
    report = measure_transaction_primitives(10)
    assert set(report["measurements"]) == set(OPERATIONS)  # type: ignore[arg-type]
    privacy = privacy_conformance([
        {"transaction_id": "transaction-1", "plan_hash": "sha256:plan"},
        {"raw_http_body": "private"},
    ])
    assert privacy["status"] == "passed"
    assert privacy["rejected_count"] == 1


def test_required_chaos_and_conformance_cli_commands() -> None:
    runner = CliRunner()
    chaos = runner.invoke(app, ["transactions-chaos", "run", "all"])
    assert chaos.exit_code == 0
    assert '"scenario_count": 25' in chaos.stdout
    conformance = runner.invoke(app, ["transactions-conformance", "run", "all"])
    assert conformance.exit_code == 0
    assert '"suite_id": "receipt_verification"' in conformance.stdout

