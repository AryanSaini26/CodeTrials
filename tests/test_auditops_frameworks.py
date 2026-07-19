from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.auditops.frameworks import (
    FRAMEWORK_PROFILE_CATEGORIES,
    affected_records,
    affected_tests,
    framework_diff,
    framework_profile,
    migration_plan,
)
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.cli import app


def test_framework_profiles_cover_required_public_mappings() -> None:
    required = {
        "agent-readiness-public",
        "aiuc-1-public-readiness",
        "owasp-agentic-public",
        "nist-ai-rmf-agent-review",
        "csa-ai-controls-informational",
        "mcp-authorization-public",
        "a2a-delegation-public",
    }

    assert required <= set(FRAMEWORK_PROFILE_CATEGORIES)
    for framework_id in sorted(required):
        profile = framework_profile(framework_id)
        assert profile.framework_id == framework_id
        assert profile.controls
        assert profile.profile_hash
        assert "not certification" in " ".join(profile.limitations)
        assert_auditops_public_artifact(profile.to_public_dict(), source=f"{framework_id}.json")


def test_aiuc_public_profile_is_informational_and_source_free() -> None:
    profile = framework_profile("aiuc-1-public-readiness")
    categories = {control.requirement_category for control in profile.controls}

    assert {"agent_identity", "delegated_authority", "tool_access"} <= categories
    assert "not certification" in json.dumps(profile.to_public_dict()).lower()


def test_framework_diff_and_migration_are_deterministic() -> None:
    first = framework_diff("agent-readiness-public", "owasp-agentic-public")
    second = framework_diff("agent-readiness-public", "owasp-agentic-public")
    tests = affected_tests(first)
    plan = migration_plan(first)
    affected_test_ids = cast("list[str]", tests["affected_test_ids"])
    steps = cast("list[str]", plan["steps"])

    assert first["diff_hash"] == second["diff_hash"]
    assert first["affected_test_ids"]
    assert tests["affected_test_count"] == len(affected_test_ids)
    assert plan["migration_required"] is True
    assert "retest affected controls" in steps


def test_affected_records_reports_hashes_only() -> None:
    diff = framework_diff("agent-readiness-public", "owasp-agentic-public")
    records: list[dict[str, object]] = [
        {"record_hash": "sha256:one", "control_ids": ["ctl-secrets", "ctl-mcp"]},
        {"record_hash": "sha256:two", "control_ids": ["ctl-unrelated"]},
    ]

    affected = affected_records(diff, records)

    assert affected["affected_record_count"] == 1
    assert affected["affected_records"] == [
        {"record_hash": "sha256:one", "affected_control_count": 1}
    ]
    assert_auditops_public_artifact(affected, source="affected-records.json")


def test_auditops_framework_cli_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    runner = CliRunner()

    install = runner.invoke(
        app,
        [
            "auditops",
            "framework",
            "install",
            "--framework",
            "aiuc-1-public-readiness",
            "--version",
            "current",
        ],
    )
    assert install.exit_code == 0, install.output

    diff = runner.invoke(
        app,
        [
            "auditops",
            "framework",
            "diff",
            "--old",
            "agent-readiness-public",
            "--new",
            "owasp-agentic-public",
        ],
    )
    assert diff.exit_code == 0, diff.output

    affected = runner.invoke(app, ["auditops", "framework", "affected-tests"])
    assert affected.exit_code == 0, affected.output

    records = runner.invoke(app, ["auditops", "framework", "affected-records"])
    assert records.exit_code == 0, records.output

    plan = runner.invoke(app, ["auditops", "framework", "migration-plan"])
    assert plan.exit_code == 0, plan.output

    latest = tmp_path / ".codetrials" / "auditops" / "latest"
    assert (latest / "framework-profile.json").is_file()
    assert (latest / "framework-diff.json").is_file()
    assert (latest / "affected-tests.json").is_file()
    assert (latest / "affected-records.json").is_file()
    assert (latest / "framework-migration-plan.json").is_file()
