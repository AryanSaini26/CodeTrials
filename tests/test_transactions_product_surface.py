# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.exchange.common import hash_obj
from codetrials.transactions.api import TRANSACTION_API_AREAS, create_transaction_api
from codetrials.transactions.readiness import (
    overall_status,
    readiness_summary,
    transaction_readiness,
)
from codetrials.transactions.receipts import build_outcome_receipt
from codetrials.transactions.sdk import TransactionsClient
from codetrials.transactions.verifier import verify_transaction_payload


def _outcome_receipt() -> dict[str, object]:
    bindings = {
        name: hash_obj({"category": name})
        for name in (
            "intent",
            "frozen_plan",
            "participants",
            "preconditions",
            "reservations",
            "approvals",
            "permits",
            "step_outcomes",
            "reconciliation",
            "compensation",
            "invariants",
            "final_state",
            "signatures",
        )
    }
    receipt = build_outcome_receipt(
        transaction_id="transaction-product-test",
        plan_hash="sha256:product-test-plan",
        step_id="",
        participant_id="",
        outcome_category="committed",
        binding_hashes=bindings,
        signed_at="2026-08-01T12:00:00Z",
    )
    return receipt.model_dump(mode="json")


def test_transaction_api_sdk_verifier_and_dashboard_registration() -> None:
    root = Path(__file__).parents[1]
    client = TestClient(create_transaction_api(root, token="test-token"))
    assert client.get("/api/transactions/v1").status_code == 401
    headers = {"Authorization": "Bearer test-token"}
    index = client.get("/api/transactions/v1", headers=headers)
    assert index.status_code == 200
    assert set(index.json()["areas"]) == set(TRANSACTION_API_AREAS)
    verification = client.post(
        "/api/transactions/v1/receipts",
        headers=headers,
        json=_outcome_receipt(),
    )
    assert verification.status_code == 200
    assert verification.json()["result"]["ok"] is True

    sdk = TransactionsClient(root)
    assert set(sdk.areas()) == set(TRANSACTION_API_AREAS)
    assert sdk.verify(_outcome_receipt())["ok"] is True
    result = verify_transaction_payload(_outcome_receipt())
    assert result is not None and result.ok
    assert sdk.pilot_appliance()["external_mutations"] == "disabled_by_default"


def test_v49_readiness_is_technically_complete_without_commercial_overclaim() -> None:
    root = Path(__file__).parents[1]
    checks = transaction_readiness(root)
    summary = readiness_summary(checks)
    assert summary["fail"] == 0
    assert overall_status(root, checks) == "fixture_research"
    commercial = [check for check in checks if not check.required]
    assert len(commercial) == 1
    assert commercial[0].status == "warn"


def test_standalone_verifier_recognizes_transaction_outcome_receipt(
    tmp_path: Path,
) -> None:
    artifact = tmp_path / "transaction-outcome-receipt.json"
    artifact.write_text(json.dumps(_outcome_receipt()), encoding="utf-8")
    result = subprocess.run(
        [
            str(Path(__file__).parents[1] / ".venv/bin/codetrials-verify"),
            str(artifact),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "transaction_outcome_receipt" in result.stdout


def test_full_fixture_cli_lifecycle(tmp_path: Path) -> None:
    root = Path(__file__).parents[1]
    subprocess.run(["git", "init", "-b", "main", str(tmp_path)], check=True, capture_output=True)
    (tmp_path / "README.md").write_text("# fixture\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "README.md"], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(tmp_path),
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-m",
            "fixture",
        ],
        check=True,
        capture_output=True,
    )
    runner = CliRunner()
    fixtures = root / "fixtures/transactions"

    def run(arguments: list[str]) -> str:
        result = runner.invoke(app, arguments, catch_exceptions=False)
        assert result.exit_code == 0, result.stdout
        return result.stdout

    previous = Path.cwd()
    try:
        os.chdir(tmp_path)
        run(["transactions", "init"])
        run([
            "transactions",
            "intent",
            "create",
            "--from",
            str(fixtures / "intents/software-release.json"),
        ])
        run([
            "transactions",
            "participants",
            "inspect",
            "--from",
            str(fixtures / "participants/release-participants.json"),
        ])
        run([
            "transactions",
            "plan",
            "compile",
            "--intent",
            str(tmp_path / ".codetrials/transactions/latest/intent.json"),
            "--steps",
            str(fixtures / "plans/software-release-steps.json"),
            "--expected-final-state",
            "released",
        ])
        plan_path = tmp_path / ".codetrials/transactions/latest/plan.json"
        run(["transactions", "plan", "validate", str(plan_path)])
        run(["transactions", "plan", "approve", "--confirm"])
        run([
            "transactions",
            "preconditions",
            "capture",
            "--plan",
            str(plan_path),
        ])
        run(["transactions", "reserve", "--plan", str(plan_path)])
        run(["transactions", "prepare"])
        run(["transactions", "commit", "--mode", "fixture"])
        assert '"valid": true' in run(["transactions", "journal", "verify"])
        run(["transactions", "reconcile"])
        run(["transactions", "receipt", "build"])
        assert '"valid": true' in run(["transactions", "receipt", "verify"])
        demo = run([
            "transactions",
            "demo",
            "run",
            "--scenario",
            "partial-release-failure-compensates",
        ])
        assert '"final_state": "compensated"' in demo
    finally:
        os.chdir(previous)
