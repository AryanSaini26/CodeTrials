from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from codetrials.external_verify import app
from codetrials.standard import AgentChangeRecord, ChangeAgent, ChangeSource

runner = CliRunner()


def test_codetrials_verify_accepts_acv_package(tmp_path: Path) -> None:
    path = tmp_path / "acv-package.json"
    path.write_text(json.dumps(_record()), encoding="utf-8")

    result = runner.invoke(app, [str(path)])

    assert result.exit_code == 0
    assert "VERIFIED" in result.stdout
    assert "agent_change_record" in result.stdout


def test_codetrials_verify_rejects_incomplete_package(tmp_path: Path) -> None:
    path = tmp_path / "acv-package.json"
    path.write_text(
        json.dumps(
            AgentChangeRecord(
                change_id="change-1",
                source=ChangeSource(type="github_pr", url="https://github.com/o/r/pull/1"),
                agent=ChangeAgent(name="unknown"),
                firewall_verdict="require_approval",
            ).model_dump()
        ),
        encoding="utf-8",
    )

    result = runner.invoke(app, [str(path)])

    assert result.exit_code == 1
    assert "FAILED" in result.stdout


def test_codetrials_verify_accepts_ai_sbom(tmp_path: Path) -> None:
    path = tmp_path / "ai-sbom.json"
    path.write_text(
        json.dumps(
            {
                "schema": "ai-sbom/1.0",
                "runtime_session_id": "runtime-1",
                "agent": {"name": "codex"},
                "evidence_manifest_sha256": "a" * 64,
            }
        ),
        encoding="utf-8",
    )

    result = runner.invoke(app, [str(path)])

    assert result.exit_code == 0
    assert "AI-SBOM" in result.stdout


def _record() -> dict[str, object]:
    return AgentChangeRecord(
        change_id="github-pr:https://github.com/o/r/pull/1",
        source=ChangeSource(
            type="github_pr",
            url="https://github.com/o/r/pull/1",
            base_sha="a" * 40,
            head_sha="b" * 40,
        ),
        agent=ChangeAgent(
            name="codex",
            vendor="openai",
            version="0.1",
            attestation_status="valid",
        ),
        intent_certificate_ref="intent.json",
        ai_sbom_ref="ai-sbom.json",
        runtime_decision_log_ref="runtime.json",
        policy_decision_ref="policy.json",
        verification_summary_ref="verification.json",
        approval_trail_ref="approvals.json",
        intelligence_mapping_ref="intelligence.json",
        evidence_bundle_ref="evidence.zip",
        firewall_verdict="block",
    ).model_dump()
