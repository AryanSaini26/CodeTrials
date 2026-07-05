# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3: deployment bundle generation and validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.enterprise.deploy import (
    DEPLOY_TARGETS,
    generate_bundle,
    scan_for_secrets,
    validate_bundle,
)


def test_docker_compose_bundle_generates_and_validates(tmp_path: Path) -> None:
    out = generate_bundle("docker-compose", tmp_path / "compose")
    assert (out / "compose.yaml").is_file()
    assert (out / ".env.example").is_file()
    assert (out / "README.md").is_file()
    result = validate_bundle(out)
    assert result["target"] == "docker-compose"
    assert result["valid"] is True
    assert result["secret_hits"] == []


def test_helm_bundle_generates_and_validates(tmp_path: Path) -> None:
    out = generate_bundle("helm", tmp_path / "helm")
    assert (out / "Chart.yaml").is_file()
    assert (out / "values.yaml").is_file()
    assert (out / "templates" / "deployment.yaml").is_file()
    result = validate_bundle(out)
    assert result["target"] == "helm"
    assert result["valid"] is True


def test_env_example_uses_placeholders_only(tmp_path: Path) -> None:
    out = generate_bundle("docker-compose", tmp_path / "compose")
    env = (out / ".env.example").read_text(encoding="utf-8")
    assert "REPLACE_ME" in env
    assert scan_for_secrets(env) == []


def test_scan_detects_real_looking_secret() -> None:
    assert scan_for_secrets("aws_key = AKIAIOSFODNN7EXAMPLE")
    assert scan_for_secrets("token: ghp_abcdefghijklmnopqrstuvwxyz0123")
    # placeholders are not flagged
    assert scan_for_secrets("password: REPLACE_ME") == []


def test_validate_flags_hardcoded_secret(tmp_path: Path) -> None:
    out = generate_bundle("docker-compose", tmp_path / "compose")
    (out / "configs" / "leaky.env").write_text("api_key = sk-abcdef0123456789abcdef\n",
                                               encoding="utf-8")
    result = validate_bundle(out)
    assert result["valid"] is False
    assert result["secret_hits"]


def test_unknown_target_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        generate_bundle("nomad", tmp_path / "x")
    assert set(DEPLOY_TARGETS) == {"docker-compose", "helm"}


def test_validate_unknown_bundle(tmp_path: Path) -> None:
    result = validate_bundle(tmp_path)
    assert result["valid"] is False
