from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.auditops.capabilities import evaluate_applicability, load_capability_scope
from codetrials.auditops.cycles import (
    build_annual_support_package,
    build_quarterly_testing_cycle,
    build_targeted_retest_plan,
    compare_before_after,
    evaluate_cycle_expiration,
)
from codetrials.auditops.execution import execute_plan
from codetrials.auditops.findings import build_remediation_plan, create_finding
from codetrials.auditops.plans import approve_plan, compile_test_plan
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.cli import app


def _run() -> dict[str, object]:
    scope = load_capability_scope(Path("fixtures/auditops/capabilities/coding-agent.json"))
    applicability = evaluate_applicability(scope).to_public_dict()
    plan = approve_plan(compile_test_plan(applicability), confirm=True)
    return execute_plan(plan, mode="fixture").to_public_dict()


def _finding() -> dict[str, object]:
    return create_finding(
        control_id="ctl-secrets",
        test_id="test-secrets",
        evidence_hash="hash-fixture-evidence",
        severity="high",
        due_date="2026-01-01",
    ).to_public_dict()


def test_targeted_retest_selects_findings_remediation_and_material_changes() -> None:
    finding = _finding()
    remediation = build_remediation_plan(finding, target_date="2030-01-01").to_public_dict()

    plan = build_targeted_retest_plan(
        source_run=_run(),
        findings=[finding],
        remediation_plans=[remediation],
        material_change_test_ids=["test-mcp"],
    )

    assert plan.selected_test_ids == ["test-mcp", "test-secrets"]
    assert "open_finding" in plan.selection_reasons
    assert "remediation_mapping" in plan.selection_reasons
    assert_auditops_public_artifact(plan.to_public_dict(), source="retest-plan.json")


def test_before_after_comparison_detects_environment_and_evidence_changes() -> None:
    before = _run()
    after = json.loads(json.dumps(before))
    after["run_id"] = "run-after-fixture"
    after["mode"] = "sandbox"
    after["results"][0]["evidence_hash"] = "changed-evidence-hash"

    comparison = compare_before_after(before, after)

    assert comparison.environment_changed is True
    assert comparison.evidence_changed is True
    assert comparison.result_changed is False
    assert comparison.comparison_hash


def test_quarterly_annual_and_expiration_artifacts_are_source_free() -> None:
    cycle = build_quarterly_testing_cycle(
        artifact_hashes=["hash-run", "hash-review"],
        current_until="2026-06-30",
    )
    annual = build_annual_support_package(
        quarterly_cycles=[cycle],
        open_finding_count=1,
        exception_count=1,
        remediation_history_count=1,
    )
    expired = evaluate_cycle_expiration(
        subject_ref=cycle.cycle_id,
        valid_until=cycle.current_until,
        today="2026-07-18",
    )

    assert cycle.ordered_steps[0] == "scope_refresh"
    assert annual.quarterly_cycle_hashes == [cycle.cycle_hash]
    assert expired.status == "expired"
    assert expired.current_display_allowed is False
    assert_auditops_public_artifact(annual.to_public_dict(), source="annual.json")


def test_auditops_cycles_cli_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    assert runner.invoke(app, ["auditops", "execute", "run"]).exit_code == 0
    assert (
        runner.invoke(
            app,
            [
                "auditops",
                "finding",
                "create",
                "--control",
                "ctl-secrets",
                "--test",
                "test-secrets",
            ],
        ).exit_code
        == 0
    )
    assert runner.invoke(app, ["auditops", "remediation", "plan"]).exit_code == 0

    retest = runner.invoke(app, ["auditops", "retest", "plan"])
    quarterly = runner.invoke(app, ["auditops", "cycle", "quarterly"])
    annual = runner.invoke(app, ["auditops", "cycle", "annual", "--open-findings", "1"])
    expiration = runner.invoke(
        app,
        [
            "auditops",
            "cycle",
            "expiration",
            "--valid-until",
            "2026-06-30",
            "--today",
            "2026-07-18",
        ],
    )

    assert retest.exit_code == 0, retest.output
    assert quarterly.exit_code == 0, quarterly.output
    assert annual.exit_code == 0, annual.output
    assert expiration.exit_code == 0, expiration.output
    payload = json.loads(
        (
            tmp_path
            / ".codetrials"
            / "auditops"
            / "latest"
            / "cycle-expiration.json"
        ).read_text(encoding="utf-8")
    )
    assert payload["current_display_allowed"] is False
