from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.control_plane import (
    ai_sbom_cyclonedx_extension,
    ai_sbom_json,
    ai_sbom_markdown,
    attestation_to_json,
    classify_pr,
    create_attestation,
    explain_ai_sbom,
    generate_ai_sbom,
    load_attestation,
    verify_ai_sbom,
    verify_attestation,
    write_ai_sbom,
)
from codetrials.control_plane.attestation import evidence_manifest_sha256
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import file_write_source, shell_command_source
from tests.git_helpers import create_repository

runner = CliRunner()


def _session_with_actions(root: Path) -> str:
    history = RunRepository(root)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix auth bug without changing CI",
        repo_id=str(root),
    )
    history.insert_runtime_session(record)
    proxy = RuntimeProxy(root, mode="observe")
    proxy.preflight(record.id, shell_command_source("ls"))
    proxy.preflight(record.id, file_write_source("src/auth/session.py"))
    return record.id


def test_attestation_create_and_verify() -> None:
    att = create_attestation(
        agent_name="claude-code", runtime_session_id="s1", repo="o/r",
        base_sha="a" * 40, head_sha="b" * 40, evidence_manifest_sha256="deadbeef",
    )
    assert verify_attestation(att) is True


def test_attestation_tamper_detected() -> None:
    att = create_attestation(
        agent_name="claude-code", runtime_session_id="s1", repo="o/r",
        base_sha="a", head_sha="b", evidence_manifest_sha256="x",
    )
    spoofed = replace(att, agent_name="totally-trusted-agent")
    assert verify_attestation(spoofed) is False


def test_attestation_roundtrip(tmp_path: Path) -> None:
    att = create_attestation(
        agent_name="codex", runtime_session_id="s2", repo="o/r",
        base_sha="a", head_sha="b", evidence_manifest_sha256="x",
    )
    path = tmp_path / "att.json"
    path.write_text(attestation_to_json(att), encoding="utf-8")
    loaded = load_attestation(path)
    assert loaded.agent_name == "codex"
    assert verify_attestation(loaded) is True


def test_attestation_boosts_classification() -> None:
    without = classify_pr(title="Update docs")
    with_att = classify_pr(title="Update docs", has_valid_attestation=True)
    assert with_att.classification == "agent"
    assert with_att.confidence > without.confidence


def test_ai_sbom_generate_and_verify(tmp_path: Path) -> None:
    session_id = _session_with_actions(tmp_path)
    history = RunRepository(tmp_path)
    sbom = generate_ai_sbom(history, session_id)
    assert sbom.agent_name == "claude-code"
    assert int(cast("int", sbom.payload["files_changed"])) >= 1
    assert sbom.payload["schema"] == "ai-sbom/1.0"
    assert sbom.payload["schema_version"] == "1.0"
    assert "intent_hash" in sbom.payload
    assert "ai_generated_files_touched" in sbom.payload
    assert "command_categories" in sbom.payload
    assert "evidence_manifest_sha256" in sbom.payload
    out = write_ai_sbom(sbom, tmp_path / "ai-sbom.json")
    assert verify_ai_sbom(history, out) is True


def test_ai_sbom_excludes_raw_content(tmp_path: Path) -> None:
    session_id = _session_with_actions(tmp_path)
    sbom = generate_ai_sbom(RunRepository(tmp_path), session_id)
    text = ai_sbom_json(sbom) + ai_sbom_markdown(sbom)
    assert "excluded by default" in text.lower()
    # Aggregate counts only — no raw command strings / file contents.
    assert "session.py" not in text


def test_ai_sbom_verify_fails_on_tamper(tmp_path: Path) -> None:
    session_id = _session_with_actions(tmp_path)
    history = RunRepository(tmp_path)
    out = write_ai_sbom(generate_ai_sbom(history, session_id), tmp_path / "s.json")

    data = json.loads(out.read_text(encoding="utf-8"))
    data["evidence_manifest_sha256"] = "0" * 64
    out.write_text(json.dumps(data), encoding="utf-8")
    assert verify_ai_sbom(history, out) is False


def test_ai_sbom_markdown_cyclonedx_and_explain(tmp_path: Path) -> None:
    session_id = _session_with_actions(tmp_path)
    sbom = generate_ai_sbom(RunRepository(tmp_path), session_id)
    markdown = write_ai_sbom(sbom, tmp_path / "ai-sbom.md", fmt="markdown")
    cdx = write_ai_sbom(
        sbom,
        tmp_path / "ai-sbom.cdx.json",
        fmt="cyclonedx-extension",
    )
    markdown.with_suffix(".json").write_text(ai_sbom_json(sbom), encoding="utf-8")
    cdx_payload = json.loads(ai_sbom_cyclonedx_extension(sbom))
    explanation = explain_ai_sbom(markdown.with_suffix(".json"))

    assert "Sensitive categories" in ai_sbom_markdown(sbom)
    assert markdown.read_text(encoding="utf-8").startswith("# AI-SBOM")
    assert json.loads(cdx.read_text(encoding="utf-8"))["bomFormat"] == "CycloneDX"
    assert cdx_payload["specVersion"] == "1.6-extension"
    assert any("AI-SBOM schema" in line for line in explanation)


def test_ai_sbom_cli_formats_and_explain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = create_repository(tmp_path / "repo")
    session_id = _session_with_actions(repo)
    monkeypatch.chdir(repo)
    json_out = repo / "ai-sbom.json"
    cdx_out = repo / "ai-sbom.cdx.json"

    generated = runner.invoke(
        app,
        ["ai-sbom", "generate", session_id, "--format", "json", "--out", str(json_out)],
    )
    generated_cdx = runner.invoke(
        app,
        [
            "ai-sbom",
            "generate",
            session_id,
            "--format",
            "cyclonedx-extension",
            "--out",
            str(cdx_out),
        ],
    )
    explained = runner.invoke(app, ["ai-sbom", "explain", str(json_out)])

    assert generated.exit_code == 0
    assert json.loads(json_out.read_text(encoding="utf-8"))["schema"] == "ai-sbom/1.0"
    assert generated_cdx.exit_code == 0
    assert json.loads(cdx_out.read_text(encoding="utf-8"))["bomFormat"] == "CycloneDX"
    assert explained.exit_code == 0
    assert "AI-SBOM schema" in explained.stdout


def test_evidence_manifest_is_stable() -> None:
    actions: list[dict[str, object]] = [{"action_type": "run_command", "status": "allowed"}]
    assert evidence_manifest_sha256(actions) == evidence_manifest_sha256(actions)
