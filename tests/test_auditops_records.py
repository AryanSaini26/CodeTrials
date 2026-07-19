from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.auditops.capabilities import evaluate_applicability, load_capability_scope
from codetrials.auditops.cycles import build_targeted_retest_plan
from codetrials.auditops.execution import execute_plan
from codetrials.auditops.findings import build_remediation_plan, create_finding
from codetrials.auditops.plans import approve_plan, compile_test_plan
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.auditops.records import (
    build_buyer_testing_summary,
    build_technical_testing_record,
    build_trust_publication_projection,
    explain_technical_testing_record,
    sign_technical_testing_record,
    verify_technical_testing_record,
)
from codetrials.auditops.review import build_default_reviewer_roster, sign_reviewer_judgment
from codetrials.cli import app
from codetrials.external_verify import app as verify_app


def _artifacts() -> tuple[
    dict[str, object],
    dict[str, object],
    dict[str, object],
    dict[str, object],
]:
    scope = load_capability_scope(Path("fixtures/auditops/capabilities/coding-agent.json"))
    applicability = evaluate_applicability(scope).to_public_dict()
    plan = approve_plan(compile_test_plan(applicability), confirm=True)
    run = execute_plan(plan, mode="fixture")
    finding = create_finding(
        control_id="ctl-secrets",
        test_id="test-secrets",
        evidence_hash="hash-fixture-evidence",
        severity="high",
        due_date="2030-01-01",
    )
    remediation = build_remediation_plan(finding, target_date="2030-01-01")
    retest = build_targeted_retest_plan(findings=[finding], remediation_plans=[remediation])
    return (
        plan.to_public_dict(),
        run.to_public_dict(),
        finding.to_public_dict(),
        retest.to_public_dict(),
    )


def test_technical_testing_record_sign_verify_and_tamper_detection() -> None:
    plan, run, finding, retest = _artifacts()
    judgment = sign_reviewer_judgment(
        assignment=build_default_reviewer_roster().assignments[2],
        judgment="accept_test_result",
        target_ref="record-fixture",
    ).to_public_dict()

    record = build_technical_testing_record(
        engagement_id="engagement-fixture",
        subject_category="coding_agent",
        scope_hash=str(plan["scope_hash"]),
        framework_versions=["agent-readiness-public"],
        test_plan=plan,
        execution_run=run,
        findings=[finding],
        retests=[retest],
        reviewer_actions=[judgment],
        validity_start="2026-07-18",
        validity_end="2027-07-18",
    )
    signed = sign_technical_testing_record(record)
    tampered = signed.to_public_dict()
    tampered["result_hash"] = "tampered-result-hash"

    assert record.signature_status == "unsigned"
    assert verify_technical_testing_record(record) is False
    assert verify_technical_testing_record(signed) is True
    assert verify_technical_testing_record(tampered) is False
    assert_auditops_public_artifact(signed.to_public_dict(), source="record.json")


def test_record_explain_summary_and_publication_projection_are_source_free() -> None:
    plan, run, finding, retest = _artifacts()
    signed = sign_technical_testing_record(
        build_technical_testing_record(
            engagement_id="engagement-fixture",
            subject_category="coding_agent",
            scope_hash=str(plan["scope_hash"]),
            framework_versions=["agent-readiness-public"],
            test_plan=plan,
            execution_run=run,
            findings=[finding],
            retests=[retest],
            validity_start="2026-07-18",
            validity_end="2027-07-18",
            supersedes_record_id="ttr-prior-fixture",
        )
    )

    explanation = explain_technical_testing_record(signed)
    summary = build_buyer_testing_summary(signed)
    projection = build_trust_publication_projection(signed)

    assert explanation["signature_verified"] is True
    assert explanation["supersedes_record_id"] == "ttr-prior-fixture"
    assert summary.current_status == "verified"
    assert projection.trust_center_status == "ready_to_publish"
    assert_auditops_public_artifact(summary.to_public_dict(), source="summary.json")


def test_auditops_record_cli_and_external_verify_flow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    fixture = Path("fixtures/auditops/capabilities/coding-agent.json").resolve()
    runner = CliRunner()
    verify_runner = CliRunner()

    assert runner.invoke(app, ["auditops", "engagement", "create"]).exit_code == 0
    assert (
        runner.invoke(app, ["auditops", "capabilities", "scope", "--from", str(fixture)]).exit_code
        == 0
    )
    assert runner.invoke(app, ["auditops", "applicability", "evaluate"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "plan", "compile"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "plan", "approve", "--confirm"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "execute", "run"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "review", "assign"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "review", "judge"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "review", "sample"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "finding", "create"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "remediation", "plan"]).exit_code == 0
    assert runner.invoke(app, ["auditops", "retest", "plan"]).exit_code == 0

    built = runner.invoke(app, ["auditops", "record", "build"])
    signed = runner.invoke(app, ["auditops", "record", "sign"])
    verified = runner.invoke(app, ["auditops", "record", "verify"])
    explained = runner.invoke(app, ["auditops", "record", "explain"])
    summarized = runner.invoke(app, ["auditops", "record", "summary"])
    projected = runner.invoke(app, ["auditops", "record", "publish-projection"])

    assert built.exit_code == 0, built.output
    assert signed.exit_code == 0, signed.output
    assert verified.exit_code == 0, verified.output
    assert explained.exit_code == 0, explained.output
    assert summarized.exit_code == 0, summarized.output
    assert projected.exit_code == 0, projected.output

    record_path = (
        tmp_path
        / ".codetrials"
        / "auditops"
        / "latest"
        / "technical-testing-record.json"
    )
    external = verify_runner.invoke(verify_app, [str(record_path)])
    record = json.loads(record_path.read_text(encoding="utf-8"))

    assert external.exit_code == 0, external.output
    assert "AuditOps Technical Testing Record VERIFIED" in external.output
    assert record["signature_status"] == "signed"
