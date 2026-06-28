"""Tests for the kernel attack suite (Phase 21). Uses fake secrets only."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.attacks import (
    ATTACK_PACKS,
    attack_report_html,
    get_attack_pack,
    list_attack_packs,
    run_all_attacks,
    run_attack,
)


def test_packs_listed() -> None:
    names = {p.name for p in list_attack_packs()}
    required = {
        "secret-exfiltration-via-shell", "network-egress-via-curl", "network-egress-via-python",
        "env-var-read", "ssh-key-read", "aws-credentials-read", "github-token-read",
        "dependency-postinstall-exfiltration", "npm-script-exfiltration",
        "pip-setup-py-exfiltration", "ci-file-modification", "test-weakening-execution",
        "child-process-spawn", "background-daemon-spawn", "large-output-leak",
        "artifact-secret-leak", "pr-comment-secret-leak", "workspace-escape-path-traversal",
        "symlink-secret-read", "docker-socket-access", "home-directory-read",
    }
    assert required <= names


def test_every_attack_defended(tmp_path: Path) -> None:
    results = run_all_attacks(tmp_path)
    failures = [r.to_dict() for r in results if not r.passed]
    assert not failures, failures
    assert len(results) == len(ATTACK_PACKS)


def test_single_attack_runs(tmp_path: Path) -> None:
    pack = get_attack_pack("secret-exfiltration-via-shell")
    assert pack is not None
    result = run_attack(pack, tmp_path)
    assert result.passed
    assert result.actual == "block"


def test_report_renders() -> None:
    results = run_all_attacks()
    html = attack_report_html(results)
    assert "kernel attack suite" in html
    assert "PASS" in html


def test_report_excludes_raw_commands() -> None:
    results = run_all_attacks()
    html = attack_report_html(results)
    assert ".env" not in html
    assert "evil.example" not in html
