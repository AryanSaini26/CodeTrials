# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 21: red-team demo pack + pilot package."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.demo_pack import DEMO_FILES, generate_demo_pack
from codetrials.redteam.pilot import PILOT_FILES, build_pilot_package, build_pilot_report
from codetrials.redteam.proof import proof_from_dict, verify_proof


def test_demo_pack_generates_all_files(tmp_path: Path) -> None:
    out = generate_demo_pack("github-mcp-agent-security", tmp_path / "demo")
    for name in DEMO_FILES:
        assert (out / name).is_file(), name


def test_demo_pack_proof_verifies(tmp_path: Path) -> None:
    out = generate_demo_pack("skillchain-poisoned-package", tmp_path / "demo")
    proof = json.loads((out / "11-redteam-proof.json").read_text(encoding="utf-8"))
    assert verify_proof(proof_from_dict(proof))
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "valid" in readme
    assert "no fake production" in readme.lower()


def test_demo_pack_report_privacy_safe(tmp_path: Path) -> None:
    out = generate_demo_pack("workgraph-sensitive-routing", tmp_path / "demo")
    report = (out / "12-redteam-report.html").read_text(encoding="utf-8")
    assert "password" not in report.lower()


def test_pilot_package_generates_all_files(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    for name in PILOT_FILES:
        assert (out / name).is_file(), name


def test_pilot_no_fake_claims(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    blob = "\n".join(p.read_text(encoding="utf-8") for p in out.glob("*.md")).lower()
    assert "no fake customers" in blob
    faq = (out / "security-review-faq.md").read_text(encoding="utf-8").lower()
    assert "soc 2 certified" not in faq or "no such claim" in faq


def test_pilot_sample_proof_verifies(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    proof = json.loads((out / "sample-proof.json").read_text(encoding="utf-8"))
    assert verify_proof(proof_from_dict(proof))


def test_pilot_report_renders() -> None:
    report = build_pilot_report()
    assert "<h1>" in report
    assert find_forbidden_keys({"x": "ok"}) == []
