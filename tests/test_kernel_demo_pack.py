"""Tests for the kernel demo pack generator (Phase 30)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from codetrials.kernel.demo_pack import DemoPackError, generate_demo_pack


def test_demo_pack_generated(tmp_path: Path) -> None:
    out = tmp_path / "kernel-demo"
    generate_demo_pack("secret-exfiltration-via-shell", out)
    expected = [
        "README.md", "01-scenario.md", "02-execution-cell.md", "03-kernel-policy.yaml",
        "04-command-result.json", "05-filesystem-report.json", "06-egress-report.json",
        "07-process-report.json", "08-secret-report.json", "09-taint-report.json",
        "10-kernel-manifest.json", "11-kernel-proof.json", "12-replay-output.txt",
        "13-evidence-bundle.zip", "14-dashboard-walkthrough.md", "demo-script-3min.md",
        "demo-script-10min.md", "architecture.md",
    ]
    for name in expected:
        assert (out / name).is_file(), name
    assert (out / "screenshots" / "README.md").is_file()


def test_evidence_bundle_is_valid(tmp_path: Path) -> None:
    out = tmp_path / "kernel-demo"
    generate_demo_pack("network-egress-via-curl", out)
    with zipfile.ZipFile(out / "13-evidence-bundle.zip") as zf:
        assert "kernel-proof.json" in zf.namelist()


def test_pack_has_no_raw_secrets(tmp_path: Path) -> None:
    out = tmp_path / "kernel-demo"
    generate_demo_pack("secret-exfiltration-via-shell", out)
    blob = ""
    for path in out.rglob("*"):
        # The compiled policy legitimately *names* secret-path patterns (e.g. ".env") as
        # deny rules; those are policy, not leaked data, so exclude the policy file.
        if path.is_file() and path.suffix != ".zip" and path.name != "03-kernel-policy.yaml":
            blob += path.read_text(encoding="utf-8", errors="replace")
    # No raw secret values or hosts (the agent's command is stored by hash only).
    assert "evil.example" not in blob
    assert "AKIA" not in blob
    # The pack explicitly disclaims fabricated business metrics.
    assert "No customer, revenue, or adoption claims are made" in blob


def test_readme_documents_verification(tmp_path: Path) -> None:
    out = tmp_path / "kernel-demo"
    generate_demo_pack("aws-credentials-read", out)
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "proof verify" in readme
    assert "bundle-verify" in readme


def test_unknown_scenario_rejected(tmp_path: Path) -> None:
    with pytest.raises(DemoPackError):
        generate_demo_pack("not-a-scenario", tmp_path / "out")
