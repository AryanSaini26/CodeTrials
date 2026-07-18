from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.cli import app
from codetrials.release.v4_5 import overall_status, v4_5_readiness
from codetrials.trustops.gate import (
    CorpusEvidence,
    FeatureMapping,
    evaluate_corpus,
    evaluate_feature_mapping,
)
from codetrials.trustops.privacy import assert_trustops_public_artifact, check_public_artifact_tree
from codetrials.trustops.reasons import all_reason_codes
from codetrials.trustops.storage import TRUSTOPS_DIRECTORIES, TrustOpsWorkspace


def test_reason_codes_include_required_answer_failures() -> None:
    codes = all_reason_codes()

    assert "TRUSTOPS_EVIDENCE_ABSENT" in codes
    assert "TRUSTOPS_HUMAN_APPROVAL_MISSING" in codes
    assert "TRUSTOPS_BUYER_VERIFICATION_FAILED" in codes
    assert len(codes) == len(set(codes))


def test_workspace_init_is_idempotent_and_private_gitignored(tmp_path: Path) -> None:
    workspace = TrustOpsWorkspace(tmp_path)

    first = workspace.init(profile="buyer-review")
    second = workspace.init(profile="buyer-review")

    assert first.initialized
    assert second.initialized
    assert second.profile == "buyer-review"
    assert set(second.directories_present) == set(TRUSTOPS_DIRECTORIES)
    assert (tmp_path / ".codetrials" / "trustops" / "private" / ".gitignore").read_text(
        encoding="utf-8"
    ) == "*\n!.gitignore\n"


def test_workspace_rejects_path_traversal_and_symlink_escape(tmp_path: Path) -> None:
    workspace = TrustOpsWorkspace(tmp_path)
    workspace.init()

    try:
        workspace.safe_child("../escape")
    except ValueError as error:
        assert "escapes" in str(error)
    else:  # pragma: no cover - defensive
        raise AssertionError("path traversal was accepted")

    symlink = tmp_path / ".codetrials" / "trustops" / "latest" / "link"
    symlink.symlink_to(tmp_path)
    try:
        workspace.safe_child("latest/link/out.json")
    except ValueError as error:
        assert "symlink" in str(error)
    else:  # pragma: no cover - defensive
        raise AssertionError("symlink escape was accepted")


def test_privacy_guard_rejects_private_keys_destinations_and_secrets(tmp_path: Path) -> None:
    assert_trustops_public_artifact(
        {
            "schema_version": "4.5",
            "review_id": "review-001",
            "requirement_category": "tool_access",
            "support_status": "unsupported",
            "evidence_hash": "f" * 64,
            "reason_codes": ["TRUSTOPS_EVIDENCE_ABSENT"],
        },
        source="safe.json",
    )

    for payload in (
        {"questionnaire_text": "private question"},
        {"contact": "person@example.invalid"},
        {"claim": "SOC 2 certified"},
        {"value": "ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
    ):
        try:
            assert_trustops_public_artifact(payload, source="bad.json")
        except ValueError:
            pass
        else:  # pragma: no cover - defensive
            raise AssertionError(f"private payload was accepted: {payload}")

    public = tmp_path / "public"
    public.mkdir()
    (public / "safe.json").write_text(json.dumps({"schema_version": "4.5"}), encoding="utf-8")
    (public / "bad.json").write_text(
        json.dumps({"email": "person@example.invalid"}),
        encoding="utf-8",
    )
    check = check_public_artifact_tree(public)
    assert check.status == "failed"
    assert (
        check.violations[0].to_public_dict()["reason_code"]
        == "TRUSTOPS_PUBLIC_PRIVACY_VIOLATION"
    )


def test_commercial_gate_keeps_missing_corpus_in_fixture_research() -> None:
    empty = evaluate_corpus(CorpusEvidence())

    assert empty.mode == "fixture_research"
    assert empty.technical_completion_can_advance_mode is False
    assert empty.missing["agent_security_questionnaires"] == 10

    complete = evaluate_corpus(
        CorpusEvidence(
            agent_security_questionnaires=10,
            agent_vendors=5,
            enterprise_reviewers=5,
            security_review_blockers=3,
            paid_design_partners=1,
            observed_problem_validated=True,
            design_partner_ready=True,
            paid_pilot_active=True,
        )
    )
    assert complete.mode == "commercially_proven"


def test_feature_mapping_deferred_without_observed_mapping() -> None:
    deferred = evaluate_feature_mapping(
        FeatureMapping(feature_id="trustops-extra-widget", mapping_kind="none")
    )
    allowed = evaluate_feature_mapping(
        FeatureMapping(
            feature_id="trustops-evidence-freshness",
            mapping_kind="evidence_request_category",
            mapped_category="freshness",
            approval_status="approved",
        )
    )

    assert deferred["decision"] == "deferred_by_scope"
    assert allowed["decision"] == "feature_allowed"


def test_trustops_cli_lifecycle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    runner = CliRunner()

    init = runner.invoke(app, ["trustops", "init", "--profile", "fixture"])
    assert init.exit_code == 0, init.output

    status = runner.invoke(app, ["trustops", "status"])
    assert status.exit_code == 0, status.output
    assert "fixture" in status.output

    reasons = runner.invoke(app, ["trustops", "reasons"])
    assert reasons.exit_code == 0, reasons.output
    assert "TRUSTOPS_EVIDENCE_ABSENT" in reasons.output

    preview = runner.invoke(app, ["trustops", "readiness", "preview"])
    assert preview.exit_code == 0, preview.output
    assert "TrustOps readiness preview" in preview.output


def test_v4_5_readiness_is_technical_not_commercial_proof() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    checks = v4_5_readiness(repo_root)
    summary = {
        status: sum(1 for check in checks if check.status == status)
        for status in ("ok", "warn", "fail")
    }

    assert summary["fail"] == 0
    assert summary["warn"] >= 1
    assert overall_status(repo_root, checks) == "fixture_research"
