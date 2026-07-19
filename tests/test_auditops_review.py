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
from codetrials.auditops.review import (
    ReviewerAssignment,
    build_default_reviewer_roster,
    build_evidence_sample,
    check_reviewer_independence,
    sign_reviewer_judgment,
    verify_reviewer_judgment,
)
from codetrials.cli import app


def _run() -> dict[str, object]:
    scope = load_capability_scope(Path("fixtures/auditops/capabilities/coding-agent.json"))
    applicability = evaluate_applicability(scope).to_public_dict()
    plan = approve_plan(compile_test_plan(applicability), confirm=True)
    return execute_plan(plan, mode="fixture").to_public_dict()


def test_evidence_sampling_records_source_free_provenance() -> None:
    run = _run()

    sample = build_evidence_sample(run, method="random_sample", sample_size=2, seed="sample-1")

    assert sample.provenance.sampling_method == "random_sample"
    assert sample.provenance.selection_seed == "sample-1"
    assert sample.provenance.population_size >= sample.provenance.sample_size
    assert sample.sample_hash
    assert_auditops_public_artifact(sample.to_public_dict(), source="evidence-sample.json")


def test_reviewer_roster_detects_independence_conflicts() -> None:
    clean = build_default_reviewer_roster()
    conflicted = build_default_reviewer_roster(include_conflict=True)

    assert clean.independence_findings == []
    categories = {finding.category for finding in conflicted.independence_findings}
    assert "vendor_independent_reviewer" in categories
    assert "conflict_status_missing" in categories
    assert "undisclosed_override" in categories
    assert "reviewer_permission_expansion" in categories
    assert_auditops_public_artifact(conflicted.to_public_dict(), source="reviewer-roster.json")


def test_signed_reviewer_judgment_is_verifiable_and_tamper_evident() -> None:
    assignment = build_default_reviewer_roster().assignments[2]

    action = sign_reviewer_judgment(
        assignment=assignment,
        judgment="accept_test_result",
        target_ref="sample-test-secrets",
    )
    tampered = action.to_public_dict()
    tampered["judgment"] = "require_retest"

    assert verify_reviewer_judgment(action) is True
    assert verify_reviewer_judgment(tampered) is False
    assert action.immutable is True


def test_auditops_review_cli_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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

    sampled = runner.invoke(app, ["auditops", "review", "sample", "--sample-size", "2"])
    assigned = runner.invoke(app, ["auditops", "review", "assign"])
    judged = runner.invoke(
        app,
        [
            "auditops",
            "review",
            "judge",
            "--assignment",
            "assign-independent-reviewer",
            "--target",
            "sample-test-secrets",
        ],
    )

    assert sampled.exit_code == 0, sampled.output
    assert assigned.exit_code == 0, assigned.output
    assert judged.exit_code == 0, judged.output
    action = json.loads(
        (
            tmp_path
            / ".codetrials"
            / "auditops"
            / "latest"
            / "reviewer-judgment.json"
        ).read_text(encoding="utf-8")
    )
    assert verify_reviewer_judgment(action) is True


def test_reviewer_selected_sample_rejects_unknown_test_ids() -> None:
    run = _run()

    try:
        build_evidence_sample(
            run,
            method="reviewer_selected",
            selected_test_ids=["test-does-not-exist"],
        )
    except ValueError as error:
        assert "unknown selected test IDs" in str(error)
    else:  # pragma: no cover - defensive
        raise AssertionError("reviewer_selected should reject unknown test IDs")


def test_independence_same_person_prepare_and_approve_detection() -> None:
    assignment = ReviewerAssignment(
        assignment_id="assign-conflicted-operator",
        reviewer_ref="reviewer-shared-fixture",
        role="test_operator",
        organization_category="operator",
        conflict_status="none",
        permissions=["prepare_evidence"],
    )
    independent = ReviewerAssignment(
        assignment_id="assign-conflicted-approver",
        reviewer_ref="reviewer-shared-fixture",
        role="independent_reviewer",
        organization_category="independent",
        conflict_status="none",
        permissions=["approve_judgment"],
    )

    roster = build_default_reviewer_roster()
    findings = {finding.category for finding in roster.independence_findings}
    conflicted_findings = {
        finding.category for finding in check_reviewer_independence([assignment, independent])
    }

    assert findings == set()
    assert "same_person_prepares_and_independently_approves" in conflicted_findings
