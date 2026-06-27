from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import replace
from pathlib import Path

from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.control_plane import attestation_to_json, create_attestation
from codetrials.standard import (
    AgentChangeRecord,
    ChangeAgent,
    ChangeSource,
    verify_standard_ai_sbom,
    verify_standard_attestation,
    verify_standard_evidence,
    verify_standard_record,
)

runner = CliRunner()


def test_verify_standard_record_uses_semantic_validation(tmp_path: Path) -> None:
    path = tmp_path / "record.json"
    path.write_text(json.dumps(_complete_record()), encoding="utf-8")

    result = verify_standard_record(path)

    assert result.ok is True
    assert result.artifact_type == "agent_change_record"


def test_verify_standard_attestation_checks_signature(tmp_path: Path) -> None:
    attestation = create_attestation(
        agent_name="codex",
        runtime_session_id="runtime-1",
        repo="o/r",
        base_sha="a",
        head_sha="b",
        evidence_manifest_sha256="c" * 64,
    )
    path = tmp_path / "attestation.json"
    path.write_text(attestation_to_json(attestation), encoding="utf-8")
    tampered = tmp_path / "tampered.json"
    tampered.write_text(
        attestation_to_json(replace(attestation, agent_name="spoof")),
        encoding="utf-8",
    )

    valid = verify_standard_attestation(path)
    invalid = verify_standard_attestation(tampered)

    assert valid.ok is True
    assert "codex" in valid.summary
    assert invalid.ok is False
    assert "signature" in invalid.summary


def test_verify_standard_ai_sbom_accepts_existing_codetrials_shape(tmp_path: Path) -> None:
    path = tmp_path / "ai-sbom.json"
    path.write_text(
        json.dumps(
            {
                "schema": "ai-sbom/0.1",
                "runtime_session_id": "runtime-1",
                "agent": {"name": "codex"},
                "evidence_manifest_sha256": "a" * 64,
            }
        ),
        encoding="utf-8",
    )

    result = verify_standard_ai_sbom(path)

    assert result.ok is True
    assert "runtime-1" in result.summary


def test_verify_standard_evidence_checks_manifest_hash(tmp_path: Path) -> None:
    archive = _evidence_zip(tmp_path, tamper_hash=False)

    result = verify_standard_evidence(archive)

    assert result.ok is True
    assert "manifest hash" in result.summary


def test_verify_standard_evidence_detects_manifest_hash_mismatch(tmp_path: Path) -> None:
    archive = _evidence_zip(tmp_path, tamper_hash=True)

    result = verify_standard_evidence(archive)

    assert result.ok is False
    assert "hash mismatch" in result.summary


def test_verify_standard_cli(tmp_path: Path) -> None:
    record = tmp_path / "record.json"
    record.write_text(json.dumps(_complete_record()), encoding="utf-8")
    attestation = create_attestation(
        agent_name="codex",
        runtime_session_id="runtime-1",
        repo="o/r",
        base_sha="a",
        head_sha="b",
        evidence_manifest_sha256="c" * 64,
    )
    attestation_path = tmp_path / "attestation.json"
    attestation_path.write_text(attestation_to_json(attestation), encoding="utf-8")
    ai_sbom = tmp_path / "ai-sbom.json"
    ai_sbom.write_text(
        json.dumps(
            {
                "runtime_session_id": "runtime-1",
                "agent": {"name": "codex"},
                "evidence_manifest_sha256": "d" * 64,
            }
        ),
        encoding="utf-8",
    )
    evidence = _evidence_zip(tmp_path, tamper_hash=False)

    record_result = runner.invoke(app, ["verify-standard", "record", str(record)])
    attestation_result = runner.invoke(
        app, ["verify-standard", "attestation", str(attestation_path)]
    )
    sbom_result = runner.invoke(app, ["verify-standard", "ai-sbom", str(ai_sbom)])
    evidence_result = runner.invoke(app, ["verify-standard", "evidence", str(evidence)])

    assert record_result.exit_code == 0
    assert "VERIFIED" in unstyle(record_result.stdout)
    assert attestation_result.exit_code == 0
    assert sbom_result.exit_code == 0
    assert evidence_result.exit_code == 0


def _evidence_zip(tmp_path: Path, *, tamper_hash: bool) -> Path:
    archive = tmp_path / ("bad-evidence.zip" if tamper_hash else "evidence.zip")
    manifest = json.dumps({"suite_run_id": "suite-1", "runs": []}, sort_keys=True).encode(
        "utf-8"
    )
    digest = "0" * 64 if tamper_hash else hashlib.sha256(manifest).hexdigest()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", manifest)
        zf.writestr("manifest.sha256", f"{digest}  manifest.json\n")
        zf.writestr("provenance.json", "{}\n")
    return archive


def _complete_record() -> dict[str, object]:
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
