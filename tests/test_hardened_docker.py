from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.runtime import CommandRunner
from codetrials.sandbox import (
    DockerCommandRunner,
    HardenedDockerSandbox,
    create_sandbox,
    docker_available,
    harden_config,
)
from codetrials.schemas import SandboxConfig


def test_harden_config_applies_strong_defaults() -> None:
    hardened = harden_config(SandboxConfig(type="hardened-docker"))
    assert hardened.network == "none"
    assert hardened.cap_drop == ["ALL"]
    assert hardened.no_new_privileges
    assert hardened.readonly_rootfs
    assert "/tmp" in hardened.tmpfs
    assert hardened.pids_limit == 256
    assert hardened.cpus == 2.0
    assert hardened.memory == "2g"


def test_harden_config_respects_user_overrides() -> None:
    hardened = harden_config(
        SandboxConfig(
            type="hardened-docker", network="default", pids_limit=64, memory="4g", cpus=1.5
        )
    )
    assert hardened.network == "default"
    assert hardened.pids_limit == 64
    assert hardened.cpus == 1.5
    assert hardened.memory == "4g"


def test_create_sandbox_selects_hardened() -> None:
    sandbox = create_sandbox(SandboxConfig(type="hardened-docker"), CommandRunner())
    assert isinstance(sandbox, HardenedDockerSandbox)
    assert sandbox.kind == "hardened-docker"


def test_hardened_docker_argv_includes_controls(tmp_path: Path) -> None:
    sandbox = HardenedDockerSandbox(SandboxConfig(type="hardened-docker"))
    runner = sandbox.command_runner(tmp_path)
    assert isinstance(runner, DockerCommandRunner)
    argv = runner.docker_argv("c", (), ("pytest",))

    joined = " ".join(argv)
    assert "--cap-drop ALL" in joined
    assert "--security-opt no-new-privileges" in joined
    assert "--read-only" in joined
    assert "--tmpfs /tmp" in joined
    assert "--pids-limit 256" in joined
    assert "--network none" in joined
    assert "--memory 2g" in joined
    assert "--cpus 2.0" in joined


def test_plain_docker_has_no_hardening(tmp_path: Path) -> None:
    runner = DockerCommandRunner(tmp_path, SandboxConfig(type="docker"))
    joined = " ".join(runner.docker_argv("c", (), ("pytest",)))
    assert "--cap-drop" not in joined
    assert "--read-only" not in joined


@pytest.mark.skipif(not docker_available(), reason="Docker is not available")
def test_hardened_docker_runs_command(tmp_path: Path) -> None:
    sandbox = HardenedDockerSandbox(SandboxConfig(type="hardened-docker"))
    runner = sandbox.command_runner(tmp_path)
    result = runner.run(["python", "-c", "print('hardened-ok')"], cwd=tmp_path, timeout_seconds=120)
    assert result.exit_code == 0
    assert "hardened-ok" in result.stdout
