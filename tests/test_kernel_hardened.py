"""Tests for the hardened-container backend (Phase 8)."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.backends.registry import get_backend
from codetrials.kernel.containers import (
    active_hardening_settings,
    build_container_config,
    hardening_report_markdown,
)
from codetrials.kernel.policy import compile_policy


def test_hardened_config_sets_all_flags(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "security-sensitive")
    config = build_container_config(tmp_path, policy, hardened=True)
    flat = " ".join(config.args)
    assert "--cap-drop" in config.args and "ALL" in config.args
    assert "no-new-privileges" in flat
    assert "--read-only" in config.args
    assert "--tmpfs" in config.args
    assert "--network" in config.args and "none" in config.args
    assert "--pids-limit" in config.args


def test_hardened_with_seccomp(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "fintech")
    profile = tmp_path / "seccomp.json"
    profile.write_text("{}", encoding="utf-8")
    config = build_container_config(tmp_path, policy, hardened=True, seccomp_profile=profile)
    assert any("seccomp=" in a for a in config.args)


def test_unhardened_omits_hardening(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "startup")
    config = build_container_config(tmp_path, policy, hardened=False)
    assert "--cap-drop" not in config.args
    assert "--read-only" not in config.args


def test_hardening_report_lists_active_settings(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "security-sensitive")
    config = build_container_config(tmp_path, policy, hardened=True)
    report = hardening_report_markdown(config)
    assert "cap-drop ALL" in report
    assert "read-only rootfs" in report
    assert "not a perfect isolation boundary" in report
    settings = active_hardening_settings(config)
    assert "cap-drop ALL" in settings
    assert "network none" in settings


def test_backend_is_hardened() -> None:
    backend = get_backend("hardened-container")
    assert backend.backend_id == "hardened-container"
    assert getattr(backend, "hardened", False) is True
