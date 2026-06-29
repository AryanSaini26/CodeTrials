"""Tests for the remediation demo pack generator (Phase 32)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from codetrials.remediation.demo_pack import DemoPackError, generate_demo_pack


def test_demo_pack_generated(tmp_path: Path) -> None:
    out = tmp_path / "remediation-demo"
    generate_demo_pack("sql-injection", out)
    expected = [
        "README.md", "01-finding.json", "02-normalized-finding.json",
        "03-exploitability-proof.json", "04-remediation-plan.json", "05-patch-attempt.json",
        "06-verified-patch-report.json", "07-risk-delta.json", "08-remediation-proof.json",
        "09-acv-package.json", "10-ai-sbom.json", "11-context-proof.json",
        "12-kernel-proof.json", "13-evidence-bundle.zip", "14-pr-comment.md",
        "15-check-run.json", "16-dashboard-walkthrough.md", "demo-script-3min.md",
        "demo-script-10min.md", "architecture.md",
    ]
    for name in expected:
        assert (out / name).is_file(), name
    assert (out / "screenshots" / "README.md").is_file()


def test_evidence_bundle_valid(tmp_path: Path) -> None:
    out = tmp_path / "remediation-demo"
    generate_demo_pack("dependency", out)
    with zipfile.ZipFile(out / "13-evidence-bundle.zip") as zf:
        assert "remediation-proof.json" in zf.namelist()


def test_readme_documents_verification(tmp_path: Path) -> None:
    out = tmp_path / "remediation-demo"
    generate_demo_pack("sql-injection", out)
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "remediate proof verify" in readme
    assert "No customer, revenue, or adoption claims" in readme


def test_pack_has_no_forbidden_data(tmp_path: Path) -> None:
    out = tmp_path / "remediation-demo"
    generate_demo_pack("secret-leak", out)
    blob = ""
    for path in out.rglob("*"):
        if path.is_file() and path.suffix != ".zip" and path.name != "01-finding.json":
            blob += path.read_text(encoding="utf-8", errors="replace")
    # 01-finding.json is the private record; public files must not leak the secret value.
    assert "AKIAIOSFODNN7EXAMPLE" not in blob


def test_unknown_scenario(tmp_path: Path) -> None:
    with pytest.raises(DemoPackError):
        generate_demo_pack("not-a-scenario", tmp_path / "x")
