# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportArgumentType=false, reportOperatorIssue=false, reportIndexIssue=false
"""Tests for the seccomp profile compiler (Phase 15)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.kernel.policy import compile_policy
from codetrials.kernel.seccomp import (
    compile_seccomp_profile,
    explain_seccomp_profile,
    load_seccomp_profile,
    seccomp_to_json,
    validate_seccomp_profile,
)


def test_profile_shape(tmp_path: Path) -> None:
    profile = compile_seccomp_profile(compile_policy(tmp_path, "startup"))
    assert profile["defaultAction"] == "SCMP_ACT_ERRNO"
    assert isinstance(profile["syscalls"], list)
    assert profile["archMap"]


def test_profile_is_valid_json(tmp_path: Path) -> None:
    profile = compile_seccomp_profile(compile_policy(tmp_path))
    text = seccomp_to_json(profile)
    reloaded = json.loads(text)
    assert reloaded["defaultAction"] == "SCMP_ACT_ERRNO"


def test_dangerous_syscalls_denied(tmp_path: Path) -> None:
    profile = compile_seccomp_profile(compile_policy(tmp_path, "security-sensitive"))
    assert validate_seccomp_profile(profile) == []
    allow_names: set[str] = set()
    for rule in profile["syscalls"]:  # type: ignore[index]
        if rule["action"] == "SCMP_ACT_ALLOW":
            allow_names |= set(rule["names"])
    assert "ptrace" not in allow_names
    assert "mount" not in allow_names


def test_network_syscalls_gated(tmp_path: Path) -> None:
    deny_net = compile_seccomp_profile(compile_policy(tmp_path, "security-sensitive"))
    allow_names: set[str] = set()
    for rule in deny_net["syscalls"]:  # type: ignore[index]
        if rule["action"] == "SCMP_ACT_ALLOW":
            allow_names |= set(rule["names"])
    assert "connect" not in allow_names


def test_validation_detects_leak() -> None:
    bad = {
        "defaultAction": "SCMP_ACT_ERRNO",
        "syscalls": [{"names": ["read", "write", "ptrace"], "action": "SCMP_ACT_ALLOW"}],
    }
    problems = validate_seccomp_profile(bad)
    assert any("ptrace" in p for p in problems)


def test_explain(tmp_path: Path) -> None:
    profile = compile_seccomp_profile(compile_policy(tmp_path))
    text = explain_seccomp_profile(profile)
    assert "Seccomp profile" in text
    assert "Limitations" in text


def test_roundtrip(tmp_path: Path) -> None:
    profile = compile_seccomp_profile(compile_policy(tmp_path))
    path = tmp_path / "seccomp.json"
    path.write_text(seccomp_to_json(profile), encoding="utf-8")
    assert validate_seccomp_profile(load_seccomp_profile(path)) == []
