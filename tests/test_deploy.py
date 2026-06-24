from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.deploy import (
    check_deployment,
    deploy_doctor,
    init_deployment,
)


def test_init_self_hosted(tmp_path: Path) -> None:
    directory = init_deployment("self-hosted", tmp_path)
    assert (directory / "docker-compose.yml").is_file()
    assert (directory / "example.env").is_file()
    assert (directory / "README.md").is_file()
    compose = (directory / "docker-compose.yml").read_text(encoding="utf-8")
    assert "runner" in compose


def test_init_docker_compose(tmp_path: Path) -> None:
    directory = init_deployment("docker-compose", tmp_path)
    assert (directory / "docker-compose.yml").is_file()


def test_init_rejects_unknown_target(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        init_deployment("kubernetes", tmp_path)


def test_check_deployment_reports_missing(tmp_path: Path) -> None:
    checks = check_deployment(tmp_path / "nope")
    assert all(not c.ok for c in checks)


def test_check_deployment_passes_after_init(tmp_path: Path) -> None:
    directory = init_deployment("self-hosted", tmp_path)
    checks = check_deployment(directory)
    assert all(c.ok for c in checks)


def test_deploy_doctor_includes_docker_and_env(tmp_path: Path) -> None:
    directory = init_deployment("self-hosted", tmp_path)
    names = {c.name for c in deploy_doctor(directory)}
    assert "docker" in names
    assert ".env" in names
