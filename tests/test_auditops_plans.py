from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.auditops.capabilities import evaluate_applicability, load_capability_scope
from codetrials.auditops.plans import approve_plan, compile_test_plan, coverage_analysis
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.cli import app


def _applicability() -> dict[str, object]:
    scope = load_capability_scope(Path("fixtures/auditops/capabilities/coding-agent.json"))
    return evaluate_applicability(scope).to_public_dict()


def test_compile_test_plan_is_deterministic_and_source_free() -> None:
    applicability = _applicability()
    first = compile_test_plan(applicability)
    second = compile_test_plan(applicability)

    assert first.plan_hash == second.plan_hash
    assert first.approval_status == "unapproved"
    assert "test-secrets" in first.test_ids
    assert "test-mcp" in first.test_ids
    assert first.dependencies
    assert_auditops_public_artifact(first.to_public_dict(), source="test-plan.json")


def test_coverage_identifies_professional_judgment_and_unsupported_controls() -> None:
    applicability = _applicability()
    plan = compile_test_plan(applicability)
    coverage = coverage_analysis(applicability, plan.tests)

    assert "ctl-secrets" in coverage.controls_with_tests
    assert coverage.controls_requiring_professional_judgment
    assert coverage.coverage_hash


def test_plan_approval_requires_explicit_confirmation() -> None:
    plan = compile_test_plan(_applicability())

    with pytest.raises(ValueError, match="requires --confirm"):
        approve_plan(plan, confirm=False)

    approved = approve_plan(plan, confirm=True, approver_role_category="engagement-lead")
    assert approved.approval_status == "approved"
    assert approved.approval_hash
    assert approved.approved_by_role_category == "engagement-lead"


def test_auditops_plan_cli_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    fixture = Path("fixtures/auditops/capabilities/coding-agent.json").resolve()
    runner = CliRunner()

    assert runner.invoke(app, ["auditops", "engagement", "create"]).exit_code == 0
    assert (
        runner.invoke(app, ["auditops", "capabilities", "scope", "--from", str(fixture)]).exit_code
        == 0
    )
    assert runner.invoke(app, ["auditops", "applicability", "evaluate"]).exit_code == 0

    compile_result = runner.invoke(app, ["auditops", "plan", "compile"])
    assert compile_result.exit_code == 0, compile_result.output

    blocked = runner.invoke(app, ["auditops", "plan", "approve"])
    assert blocked.exit_code == 1
    assert "requires --confirm" in blocked.output

    approved = runner.invoke(app, ["auditops", "plan", "approve", "--confirm"])
    assert approved.exit_code == 0, approved.output

    plan_path = tmp_path / ".codetrials" / "auditops" / "latest" / "test-plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    assert plan["approval_status"] == "approved"
    assert plan["approval_hash"]
