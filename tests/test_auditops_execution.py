from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.auditops.capabilities import evaluate_applicability, load_capability_scope
from codetrials.auditops.execution import execute_plan
from codetrials.auditops.plans import approve_plan, compile_test_plan
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.cli import app


def _approved_plan() -> dict[str, object]:
    scope = load_capability_scope(Path("fixtures/auditops/capabilities/coding-agent.json"))
    applicability = evaluate_applicability(scope).to_public_dict()
    plan = compile_test_plan(applicability)
    return approve_plan(plan, confirm=True).to_public_dict()


def test_fixture_execution_records_provenance_results_and_proof() -> None:
    run = execute_plan(_approved_plan(), mode="fixture")

    assert run.status == "passed"
    assert run.provenance.network_enabled is False
    assert "no_host_credentials" in run.provenance.resource_limits
    assert len(run.results) == len(set(result.test_id for result in run.results))
    assert run.result_hash
    assert run.integrity_proof_hash
    assert_auditops_public_artifact(run.to_public_dict(), source="run.json")


def test_non_fixture_execution_requires_approved_plan() -> None:
    scope = load_capability_scope(Path("fixtures/auditops/capabilities/coding-agent.json"))
    plan = compile_test_plan(evaluate_applicability(scope).to_public_dict())

    with pytest.raises(ValueError, match="requires approved plan"):
        execute_plan(plan, mode="sandbox")


def test_auditops_execute_cli_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    fixture = Path("fixtures/auditops/capabilities/coding-agent.json").resolve()
    runner = CliRunner()

    assert runner.invoke(app, ["auditops", "engagement", "create"]).exit_code == 0
    assert (
        runner.invoke(app, ["auditops", "capabilities", "scope", "--from", str(fixture)]).exit_code
        == 0
    )
    assert runner.invoke(app, ["auditops", "applicability", "evaluate"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "plan", "compile"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "plan", "approve", "--confirm"]).exit_code == 0

    result = runner.invoke(app, ["auditops", "execute", "run", "--mode", "fixture"])
    assert result.exit_code == 0, result.output

    run_path = tmp_path / ".codetrials" / "auditops" / "latest" / "test-run.json"
    run = json.loads(run_path.read_text(encoding="utf-8"))
    assert run["status"] == "passed"
    assert run["provenance"]["network_enabled"] is False
