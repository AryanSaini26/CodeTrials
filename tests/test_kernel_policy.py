"""Tests for the kernel policy compiler (Phase 4)."""

from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.kernel.policy import (
    RISK_TOLERANCES,
    KernelPolicyError,
    classify_command_against_policy,
    compile_policy,
    explain_policy,
    load_policy,
    policy_from_dict,
    policy_hash,
    policy_to_yaml,
    simulate_policy,
    validate_policy,
)


def test_compiles_for_all_risk_tolerances(tmp_path: Path) -> None:
    for tolerance in RISK_TOLERANCES:
        policy = compile_policy(tmp_path, tolerance)
        assert policy.risk_tolerance == tolerance
        assert validate_policy(policy) == []
        assert policy.network.default == "deny"
        assert ".env" in policy.filesystem.denied_paths


def test_unknown_tolerance_rejected(tmp_path: Path) -> None:
    with pytest.raises(KernelPolicyError):
        compile_policy(tmp_path, "yolo")


def test_security_sensitive_blocks_package_registry(tmp_path: Path) -> None:
    strict = compile_policy(tmp_path, "security-sensitive")
    assert strict.network.allowed_categories == ()
    relaxed = compile_policy(tmp_path, "open-source")
    assert "package_registry" in relaxed.network.allowed_categories


def test_codeowners_and_sensitive_dirs_shape_policy(tmp_path: Path) -> None:
    (tmp_path / "CODEOWNERS").write_text("* @team\n", encoding="utf-8")
    (tmp_path / "terraform").mkdir()
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    policy = compile_policy(tmp_path, "startup")
    assert "codeowners" in policy.sources
    assert "CODEOWNERS" in policy.filesystem.write_requires_approval
    assert "terraform/**" in policy.filesystem.write_requires_approval
    assert ".github/workflows/**" in policy.filesystem.write_requires_approval


def test_context_firewall_and_intelligence_sources(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "context").mkdir(parents=True)
    advisories = tmp_path / ".codetrials" / "intelligence" / "advisories"
    advisories.mkdir(parents=True)
    (advisories / "adv1.json").write_text("{}", encoding="utf-8")
    policy = compile_policy(tmp_path, "startup")
    assert "context-firewall" in policy.sources
    assert any(s.startswith("intelligence-advisories:") for s in policy.sources)
    assert policy.context.require_approval_from_untrusted_context is True


def test_roundtrip_yaml(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "fintech")
    path = tmp_path / "k.policy.yaml"
    path.write_text(policy_to_yaml(policy), encoding="utf-8")
    loaded = load_policy(path)
    assert loaded.to_dict() == policy.to_dict()
    assert policy_hash(loaded) == policy_hash(policy)


def test_explain_covers_all_sections(tmp_path: Path) -> None:
    text = explain_policy(compile_policy(tmp_path, "startup"))
    for heading in ("Filesystem", "Network", "Environment", "Process", "Resources", "Context"):
        assert f"## {heading}" in text


def test_validate_detects_unsafe_policy(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "startup")
    broken = policy_from_dict({**policy.to_dict(), "mode": "chaos"})
    assert any("mode" in p for p in validate_policy(broken))
    open_net = policy.to_dict()
    open_net["filesystem"] = {**open_net["filesystem"], "default_write": "anywhere"}  # type: ignore[index]
    assert validate_policy(policy_from_dict(open_net))


def test_command_classification(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "startup")
    assert classify_command_against_policy("curl http://x", policy) == "block"
    assert classify_command_against_policy("pip install requests", policy) == "require_approval"
    assert classify_command_against_policy("python -m pytest", policy) == "allow"


def test_simulation_without_history(tmp_path: Path) -> None:
    policy = compile_policy(tmp_path, "startup")
    sim = simulate_policy(policy, tmp_path, "90d")
    assert sim.commands_seen > 0
    assert sim.would_block >= 1  # the sample contains curl
    assert sim.would_require_approval >= 1  # the sample contains pip install
