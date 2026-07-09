# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit security review package tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.security_review import (
    FORBIDDEN_CLAIMS,
    PACKAGE_FILES,
    build_security_review_package,
    validate_security_review_package,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_security_review_package_writes_requested_layout(tmp_path: Path) -> None:
    result = build_security_review_package(tmp_path / "launch-security-review-package")

    assert len(result.files) == len(PACKAGE_FILES)
    assert validate_security_review_package(result.directory) == ()
    for filename in PACKAGE_FILES:
        assert (result.directory / filename).is_file()

    proof = json.loads(
        (result.directory / "sample-proof-verification.json").read_text(encoding="utf-8")
    )
    assert proof["sample_only"] is True
    assert proof["verified"] is True
    assert proof["verification_hash"]


def test_launch_security_review_package_documents_privacy_and_permissions(tmp_path: Path) -> None:
    result = build_security_review_package(tmp_path / "review")

    privacy = (result.directory / "privacy.md").read_text(encoding="utf-8").lower()
    data_handling = (result.directory / "data-handling.md").read_text(encoding="utf-8").lower()
    github = (result.directory / "github-permissions.md").read_text(encoding="utf-8").lower()
    mcp = (result.directory / "mcp-sensor.md").read_text(encoding="utf-8").lower()
    ci = (result.directory / "ci-telemetry.md").read_text(encoding="utf-8").lower()
    faq = (result.directory / "security-faq.md").read_text(encoding="utf-8").lower()

    assert "source-free" in privacy
    assert "does not upload" in data_handling
    assert "least-privilege" in github
    assert "observe-first" in github
    assert "attestation" in mcp
    assert "status, check, workflow, duration, and policy buckets" in ci
    assert "does launch kit require source code" in faq


def test_launch_security_review_package_has_no_unsupported_claims(tmp_path: Path) -> None:
    result = build_security_review_package(tmp_path / "review")
    combined = "\n".join(
        path.read_text(encoding="utf-8").lower()
        for path in result.files
        if path.suffix in {".md", ".html", ".json"}
    )

    for claim in FORBIDDEN_CLAIMS:
        assert claim not in combined
    assert "super-secret" not in combined
    assert "test@example.com" not in combined


def test_launch_security_review_validate_reports_missing_files(tmp_path: Path) -> None:
    directory = tmp_path / "review"
    directory.mkdir()
    (directory / "README.md").write_text("# partial\n", encoding="utf-8")

    issues = validate_security_review_package(directory)

    assert any("missing required file" in issue for issue in issues)


def test_launch_security_review_package_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    result = runner.invoke(
        app,
        [
            "launch",
            "security-review-package",
            "--out",
            "launch-security-review-package",
        ],
    )

    assert result.exit_code == 0, result.output
    package = root / "launch-security-review-package"
    assert (package / "README.md").is_file()
    assert (package / "security-faq.md").is_file()
    assert "Launch Kit security review package" in result.output
