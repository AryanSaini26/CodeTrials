from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest
from click import unstyle
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_incident_evidence_bundle,
    verify_incident_evidence_bundle,
)
from tests.git_helpers import create_repository
from tests.test_incident_proof import full_incident_fixture

runner = CliRunner()


def test_incident_evidence_bundle_builds_and_verifies(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)

    bundle = build_incident_evidence_bundle(root, "latest", tmp_path / "incident.zip")
    verification = verify_incident_evidence_bundle(bundle)

    assert verification.verified
    assert verification.proof_verified
    assert verification.members_checked >= 13
    with zipfile.ZipFile(bundle) as archive:
        names = set(archive.namelist())
    assert {
        "README.md",
        "incident.json",
        "linked-release.json",
        "timeline.json",
        "causal-graph.json",
        "attribution.json",
        "failure-classification.json",
        "impact.json",
        "recovery-plan.json",
        "recovery-verification.json",
        "postmortem.md",
        "followups.json",
        "policy-update-plan.json",
        "incident-proof.json",
        "verification-output.txt",
    } <= names


def test_incident_evidence_bundle_missing_artifact_fails(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)
    bundle = build_incident_evidence_bundle(root, "latest", tmp_path / "incident.zip")

    _rewrite_zip(bundle, drop={"timeline.json"})
    verification = verify_incident_evidence_bundle(bundle)

    assert not verification.verified
    assert "missing member: timeline.json" in verification.problems


def test_incident_evidence_bundle_tampered_artifact_fails(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)
    bundle = build_incident_evidence_bundle(root, "latest", tmp_path / "incident.zip")

    _rewrite_zip(bundle, replace={"attribution.json": b'{"classification":"unlikely"}\n'})
    verification = verify_incident_evidence_bundle(bundle)

    assert not verification.verified
    assert "hash mismatch: attribution.json" in verification.problems
    assert "proof hash mismatch: attribution.json" in verification.problems


def test_incident_evidence_bundle_public_safe_and_links_evidence(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)
    bundle = build_incident_evidence_bundle(root, "latest", tmp_path / "incident.zip")

    with zipfile.ZipFile(bundle) as archive:
        links = json.loads(archive.read("evidence-links.json").decode("utf-8"))
        all_text = "\n".join(
            archive.read(name).decode("utf-8", errors="ignore")
            for name in archive.namelist()
            if not name.endswith("/")
        )

    assert links["linked_release_id"] == "ctrel_payment_ai_001"
    assert links["release_evidence"]
    assert links["remediation_evidence"]
    assert links["validation_evidence"]
    for forbidden in ("raw logs", "person@example.com", "sk-live-"):
        assert forbidden not in all_text.lower()


def test_incident_evidence_bundle_cli_build_verify_and_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    full_incident_fixture(root)
    bundle = tmp_path / "incident-evidence-bundle.zip"

    built = runner.invoke(app, ["incident", "evidence", "latest", "--out", str(bundle)])
    verified = runner.invoke(app, ["incident", "evidence", "verify", str(bundle)])
    explained = runner.invoke(app, ["incident", "evidence", "explain", str(bundle)])

    assert built.exit_code == 0
    assert bundle.is_file()
    assert verified.exit_code == 0
    assert "verified" in verified.output
    assert explained.exit_code == 0
    assert "Incident evidence bundle" in unstyle(explained.output)


def _rewrite_zip(
    bundle: Path,
    *,
    drop: set[str] | None = None,
    replace: dict[str, bytes] | None = None,
) -> None:
    drop = drop or set()
    replace = replace or {}
    contents: dict[str, bytes] = {}
    with zipfile.ZipFile(bundle, "r") as archive:
        for name in archive.namelist():
            if name not in drop:
                contents[name] = replace.get(name, archive.read(name))
    with zipfile.ZipFile(bundle, "w") as archive:
        for name, data in contents.items():
            archive.writestr(name, data)
