from __future__ import annotations

import json
from pathlib import Path

from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.control_plane import attestation_to_json, create_attestation
from codetrials.standard import (
    AgentChangeRecord,
    ChangeAgent,
    ChangeSource,
    build_agent_change_record,
    explain_standard_record,
    export_standard_schemas,
    list_standard_artifacts,
    schema_for_artifact,
    validate_pr_standard,
    validate_standard_record,
)

runner = CliRunner()


def test_standard_exports_versioned_json_schemas(tmp_path: Path) -> None:
    written = export_standard_schemas(tmp_path / "standards")

    assert len(written) == 13
    index = json.loads((tmp_path / "standards" / "index.json").read_text(encoding="utf-8"))
    assert index["version"] == "1.0"
    assert len(index["artifacts"]) == 12
    schema = json.loads(
        (tmp_path / "standards" / "agent-change-record.schema.json").read_text(
            encoding="utf-8"
        )
    )
    assert schema["title"] == "Agent Change Record"
    assert "firewall_verdict" in schema["properties"]


def test_standard_lists_and_shows_artifacts() -> None:
    names = {artifact.name for artifact in list_standard_artifacts()}
    schema = schema_for_artifact("agent-change-record")

    assert "agent_change_record" in names
    assert "ai_sbom" in names
    assert "policy_proof" in names
    assert schema["title"] == "Agent Change Record"


def test_agent_change_record_validation_explains_missing_pieces() -> None:
    record = AgentChangeRecord(
        change_id="change-1",
        source=ChangeSource(type="github_pr", url="https://github.com/o/r/pull/1"),
        agent=ChangeAgent(name="claude-code", attestation_status="missing"),
        firewall_verdict="require_approval",
    ).model_dump()

    result = validate_standard_record(record)
    explanation = explain_standard_record(record)

    assert result.valid is False
    assert "missing AI-SBOM reference (ai_sbom_ref)" in result.errors
    assert "agent attestation is missing" in result.errors
    assert any("Missing/invalid pieces" in line for line in explanation)


def test_complete_agent_change_record_is_valid() -> None:
    record = _complete_record()

    result = validate_standard_record(record)

    assert result.valid is True
    assert result.errors == ()


def test_agent_change_record_can_be_built_from_existing_attestation(
    tmp_path: Path,
) -> None:
    attestation = create_attestation(
        agent_name="codex",
        agent_vendor="openai",
        adapter_version="0.1",
        runtime_session_id="runtime-1",
        repo="o/r",
        base_sha="a" * 40,
        head_sha="b" * 40,
        evidence_manifest_sha256="c" * 64,
    )
    attestation_path = tmp_path / "attestation.json"
    attestation_path.write_text(attestation_to_json(attestation), encoding="utf-8")

    record = build_agent_change_record(
        pr_url="https://github.com/o/r/pull/1",
        intent_certificate_path=tmp_path / "intent.json",
        attestation_path=attestation_path,
        ai_sbom_path=tmp_path / "ai-sbom.json",
        runtime_decision_log_path=tmp_path / "runtime.json",
        policy_decision_path=tmp_path / "policy.json",
        verification_summary_path=tmp_path / "verify.json",
        approval_trail_path=tmp_path / "approvals.json",
        intelligence_mapping_path=tmp_path / "intelligence.json",
        evidence_bundle_path=tmp_path / "evidence.zip",
    )

    assert record.agent.name == "codex"
    assert record.agent.attestation_status == "valid"
    assert record.source.base_sha == "a" * 40
    assert validate_standard_record(record.model_dump()).valid is True


def test_validate_pr_detects_source_mismatch() -> None:
    result = validate_pr_standard(
        "https://github.com/o/r/pull/2",
        record=_complete_record(pr_url="https://github.com/o/r/pull/1"),
    )

    assert result.valid is False
    assert any("does not match PR URL" in error for error in result.errors)


def test_standard_cli_export_validate_explain_and_validate_pr(tmp_path: Path) -> None:
    record_path = tmp_path / "agent-change-record.json"
    record_path.write_text(json.dumps(_complete_record()), encoding="utf-8")
    incomplete_path = tmp_path / "incomplete.json"
    incomplete_path.write_text(
        json.dumps(
            AgentChangeRecord(
                change_id="change-2",
                source=ChangeSource(type="github_pr", url="https://github.com/o/r/pull/1"),
                agent=ChangeAgent(name="unknown"),
                firewall_verdict="require_approval",
            ).model_dump()
        ),
        encoding="utf-8",
    )

    exported = runner.invoke(app, ["standard", "export", "--out", str(tmp_path / "schemas")])
    listed = runner.invoke(app, ["standard", "list"])
    shown = runner.invoke(app, ["standard", "show", "agent-change-record"])
    valid = runner.invoke(app, ["standard", "validate", str(record_path)])
    invalid = runner.invoke(app, ["standard", "validate", str(incomplete_path)])
    explained = runner.invoke(app, ["standard", "explain", str(incomplete_path)])
    pr_valid = runner.invoke(
        app,
        [
            "standard",
            "validate-pr",
            "--pr",
            "https://github.com/o/r/pull/1",
            "--record",
            str(record_path),
        ],
    )

    assert exported.exit_code == 0
    assert (tmp_path / "schemas" / "agent-change-record.schema.json").is_file()
    assert listed.exit_code == 0
    assert "agent_change_record" in listed.stdout
    assert shown.exit_code == 0
    assert "Agent Change Record" in shown.stdout
    assert valid.exit_code == 0
    assert "Valid" in unstyle(valid.stdout)
    assert invalid.exit_code == 1
    assert "missing AI-SBOM" in invalid.stderr
    assert explained.exit_code == 0
    assert "agent attestation is missing" in explained.stdout
    assert pr_valid.exit_code == 0


def _complete_record(pr_url: str = "https://github.com/o/r/pull/1") -> dict[str, object]:
    return AgentChangeRecord(
        change_id=f"github-pr:{pr_url}",
        source=ChangeSource(
            type="github_pr",
            url=pr_url,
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
