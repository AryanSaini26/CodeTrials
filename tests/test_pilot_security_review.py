# pyright: reportUnknownMemberType=false

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.security_review import (
    FORBIDDEN_CLAIMS,
    PACKAGE_FILES,
    build_security_review_package,
)


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot security review\n", encoding="utf-8")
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


def test_security_review_package_writes_requested_layout(tmp_path: Path) -> None:
    result = build_security_review_package(tmp_path, tmp_path / "review")

    assert result.directory == tmp_path / "review"
    assert {path.name for path in result.files} == set(PACKAGE_FILES)
    for name in PACKAGE_FILES:
        assert (tmp_path / "review" / name).is_file(), name

    manifest = json.loads((tmp_path / "review" / "github-app-manifest.json").read_text())
    schema = json.loads((tmp_path / "review" / "telemetry-schema.json").read_text())
    proof = json.loads((tmp_path / "review" / "sample-proof.json").read_text())
    assert manifest["name"]
    assert schema["privacy_profile"] == "source-free"
    assert proof["status"] == "sample_only"


def test_security_review_package_documents_privacy_and_data_handling(tmp_path: Path) -> None:
    build_security_review_package(tmp_path, tmp_path / "review")

    privacy = (tmp_path / "review" / "privacy.md").read_text(encoding="utf-8").lower()
    data = (tmp_path / "review" / "data-handling.md").read_text(encoding="utf-8").lower()
    permissions = (tmp_path / "review" / "permissions.md").read_text(encoding="utf-8").lower()
    threat_model = (tmp_path / "review" / "threat-model.md").read_text(encoding="utf-8").lower()

    assert "source-free" in privacy
    assert "raw" in privacy and "prompts" in privacy
    assert "data minimization" in data
    assert "private keys are not generated" in permissions
    assert "threat model" in threat_model


def test_security_review_package_has_no_unsupported_claims(tmp_path: Path) -> None:
    result = build_security_review_package(tmp_path, tmp_path / "review")

    combined = "\n".join(path.read_text(encoding="utf-8").lower() for path in result.files)
    for claim in FORBIDDEN_CLAIMS:
        assert claim not in combined
    assert "not a certification" in combined
    assert "sample" in combined


def test_pilot_security_review_package_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    result = runner.invoke(
        app,
        ["pilot", "security-review-package", "--out", "pilot-security-review-package"],
    )

    assert result.exit_code == 0, result.output
    assert "pilot security review package" in result.output
    package = tmp_path / "pilot-security-review-package"
    assert (package / "README.md").is_file()
    assert (package / "threat-model.md").is_file()
    assert (package / "privacy-policy.yaml").is_file()
