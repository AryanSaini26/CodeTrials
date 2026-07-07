from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.config import (
    default_pilot_config,
    load_pilot_config,
    parse_pilot_config,
    render_pilot_config,
    write_default_pilot_config,
)
from codetrials.pilot.deploy import (
    generate_deploy_bundle,
    security_check_deploy_bundle,
    validate_deploy_bundle,
)


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot config\n", encoding="utf-8")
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


def test_pilot_config_default_round_trip(tmp_path: Path) -> None:
    config = default_pilot_config()
    assert config.mode == "observe_only"
    assert config.privacy_profile == "source-free"
    assert config.integrations.github_app == "enabled"
    assert config.downstream.redteam == "optional"

    path = tmp_path / "pilot-config.yaml"
    write_default_pilot_config(path)
    loaded = load_pilot_config(path)

    assert loaded == config
    assert "mode: observe_only" in render_pilot_config(loaded)


def test_pilot_config_rejects_invalid_and_strict_fields() -> None:
    invalid = """
version: "1.0"
mode: unsafe
deployment_target: docker-compose
privacy_profile: source-free
integrations: {}
downstream: {}
"""
    strict = """
version: "1.0"
mode: observe_only
deployment_target: docker-compose
privacy_profile: source-free
integrations: {}
downstream: {}
extra_field: nope
"""

    for text in (invalid, strict, "[]"):
        try:
            parse_pilot_config(text)
        except ValueError as error:
            assert "pilot config" in str(error)
        else:  # pragma: no cover - assertion clarity
            raise AssertionError("invalid config unexpectedly parsed")


def test_pilot_config_cli_init_validate_show(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    init = runner.invoke(app, ["pilot", "config", "init", "--out", "pilot-config.yaml"])
    assert init.exit_code == 0, init.output
    assert (tmp_path / "pilot-config.yaml").is_file()

    validate = runner.invoke(app, ["pilot", "config", "validate", "pilot-config.yaml"])
    assert validate.exit_code == 0, validate.output
    assert "mode=observe_only" in validate.output

    show = runner.invoke(app, ["pilot", "config", "show"])
    assert show.exit_code == 0, show.output
    assert "source-free" in show.output


def test_deploy_bundle_generation_validation_and_security(tmp_path: Path) -> None:
    docker = tmp_path / "docker"
    helm = tmp_path / "helm"

    docker_result = generate_deploy_bundle("docker-compose", docker)
    helm_result = generate_deploy_bundle("helm", helm)

    assert docker_result.valid
    assert (docker / "compose.yaml").is_file()
    assert (docker / ".env.example").is_file()
    assert (docker / "configs" / "privacy-policy.yaml").is_file()
    assert (docker / "volumes").is_dir()
    assert helm_result.valid
    assert (helm / "Chart.yaml").is_file()
    assert (helm / "templates" / "network-policy.yaml").is_file()

    assert validate_deploy_bundle(docker).valid
    assert validate_deploy_bundle(helm).valid
    assert security_check_deploy_bundle(docker).valid
    assert security_check_deploy_bundle(helm).valid

    (docker / ".env.example").write_text(
        "CODETRIALS_PRIVACY_PROFILE=source-free\nGITHUB_TOKEN=ghp_0123456789abcdef0123456789abcdef\n",
        encoding="utf-8",
    )
    security = security_check_deploy_bundle(docker)
    assert not security.valid
    assert security.findings


def test_deploy_cli_bundle_validate_security_check(tmp_path: Path) -> None:
    runner = CliRunner()
    docker = tmp_path / "deploy" / "docker"
    helm = tmp_path / "deploy" / "helm"

    docker_bundle = runner.invoke(
        app,
        ["pilot", "deploy", "bundle", "--target", "docker-compose", "--out", str(docker)],
    )
    assert docker_bundle.exit_code == 0, docker_bundle.output

    helm_bundle = runner.invoke(
        app,
        ["pilot", "deploy", "bundle", "--target", "helm", "--out", str(helm)],
    )
    assert helm_bundle.exit_code == 0, helm_bundle.output

    for path in (docker, helm):
        validate = runner.invoke(app, ["pilot", "deploy", "validate", str(path)])
        assert validate.exit_code == 0, validate.output
        security = runner.invoke(app, ["pilot", "deploy", "security-check", str(path)])
        assert security.exit_code == 0, security.output
