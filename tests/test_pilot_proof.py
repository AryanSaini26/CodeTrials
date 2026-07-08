# pyright: reportUnknownMemberType=false

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.event_store import store_events
from codetrials.pilot.proof import (
    PROOF_ARTIFACTS,
    build_pilot_proof,
    explain_pilot_proof,
    verify_pilot_proof,
    write_pilot_proof_bundle,
)
from codetrials.pilot.refresh import refresh_once
from codetrials.pilot.runtime_report import write_runtime_report
from codetrials.pilot.runtime_store import init_runtime_layout
from codetrials.pilot.security_review import build_security_review_package
from codetrials.pilot.telemetry_normalizer import normalize_event


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot proof\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=t@t",
            "-c",
            "user.name=t",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "-m",
            "init",
        ],
        cwd=path,
        check=True,
    )


def _prepare_complete_pilot(repo_root: Path) -> Path:
    latest = init_runtime_layout(repo_root)
    event = normalize_event(
        "mcp",
        {
            "tool_category": "repo",
            "permission_category": "file_read",
            "input_label": "repo_internal",
            "decision_category": "allowed",
        },
        0,
    )
    normalized = latest / "normalized-telemetry.json"
    normalized.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "event_count": 1,
                "source_counts": {"mcp": 1},
                "events": [event],
                "privacy": (
                    "source-free; categories, buckets, hashes, labels, decisions, and risk only"
                ),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    store_events(normalized, latest / "pilot-events.jsonl")
    refresh_once(repo_root, out=latest / "refresh-result.json")
    build_security_review_package(repo_root, repo_root / "pilot-security-review-package")
    write_runtime_report(repo_root, latest / "pilot-report.html", fmt="html")
    return latest


def test_pilot_proof_generates_and_verifies(tmp_path: Path) -> None:
    _prepare_complete_pilot(tmp_path)
    proof_path = tmp_path / "pilot-proof.json"

    payload = build_pilot_proof(tmp_path, proof_path)
    result = verify_pilot_proof(tmp_path, proof_path)

    assert payload["artifact_count"] == len(PROOF_ARTIFACTS)
    assert result["valid"] is True
    assert "All required pilot proof hashes verify." in explain_pilot_proof(tmp_path, proof_path)


def test_pilot_proof_detects_tampered_telemetry(tmp_path: Path) -> None:
    latest = _prepare_complete_pilot(tmp_path)
    proof_path = tmp_path / "pilot-proof.json"
    build_pilot_proof(tmp_path, proof_path)

    with (latest / "normalized-telemetry.json").open("a", encoding="utf-8") as handle:
        handle.write("\n")
    result = verify_pilot_proof(tmp_path, proof_path)

    assert result["valid"] is False
    assert "normalized_telemetry: sha256 mismatch" in cast(list[str], result["errors"])


def test_pilot_proof_detects_tampered_privacy_policy(tmp_path: Path) -> None:
    latest = _prepare_complete_pilot(tmp_path)
    proof_path = tmp_path / "pilot-proof.json"
    build_pilot_proof(tmp_path, proof_path)

    with (latest / "privacy-policy.yaml").open("a", encoding="utf-8") as handle:
        handle.write("\n# reviewer note\n")
    result = verify_pilot_proof(tmp_path, proof_path)

    assert result["valid"] is False
    assert "privacy_policy: sha256 mismatch" in cast(list[str], result["errors"])


def test_pilot_proof_requires_all_artifacts(tmp_path: Path) -> None:
    init_runtime_layout(tmp_path)

    with pytest.raises(ValueError, match="missing required proof artifact"):
        build_pilot_proof(tmp_path, tmp_path / "pilot-proof.json")


def test_pilot_proof_public_payload_excludes_forbidden_data(tmp_path: Path) -> None:
    _prepare_complete_pilot(tmp_path)
    proof_path = tmp_path / "pilot-proof.json"
    build_pilot_proof(tmp_path, proof_path)

    text = proof_path.read_text(encoding="utf-8").lower()
    for forbidden in ("raw_prompt", "raw_log", "raw_diff", "source_code", "secret_value"):
        assert forbidden not in text
    assert "artifact_hashes" in text


def test_pilot_proof_cli_and_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    _prepare_complete_pilot(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    latest = runner.invoke(app, ["pilot", "proof", "latest", "--out", "pilot-proof.json"])
    assert latest.exit_code == 0, latest.output
    assert (tmp_path / "pilot-proof.json").is_file()

    verify = runner.invoke(app, ["pilot", "proof", "verify", "pilot-proof.json"])
    assert verify.exit_code == 0, verify.output
    assert "Pilot proof valid: True" in verify.output

    explain = runner.invoke(app, ["pilot", "proof", "explain", "pilot-proof.json"])
    assert explain.exit_code == 0, explain.output
    assert "All required pilot proof hashes verify." in explain.output

    bundle = runner.invoke(
        app,
        ["pilot", "proof", "bundle", "latest", "--out", "pilot-proof-bundle.zip"],
    )
    assert bundle.exit_code == 0, bundle.output
    assert (tmp_path / "pilot-proof-bundle.zip").is_file()
    assert write_pilot_proof_bundle(tmp_path, tmp_path / "second-bundle.zip").is_file()
