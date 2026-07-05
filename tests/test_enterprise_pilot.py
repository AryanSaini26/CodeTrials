# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 25: enterprise pilot package."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.pilot import PILOT_FILES, build_pilot_package, build_pilot_report
from codetrials.enterprise.proof import proof_from_dict, verify_proof


def test_pilot_package_generates_all_files(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    for name in PILOT_FILES:
        assert (out / name).is_file(), name


def test_buyer_one_pager_and_faq_present(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    one_pager = (out / "buyer-one-pager.md").read_text(encoding="utf-8")
    faq = (out / "security-review-faq.md").read_text(encoding="utf-8")
    assert "one-pager" in one_pager.lower()
    assert "secrets" in faq.lower()


def test_no_fake_traction_claims(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    blob = "\n".join(p.read_text(encoding="utf-8") for p in out.glob("*.md")).lower()
    # honest posture: explicitly no fake customers/revenue/compliance
    assert "no fake customers" in blob
    assert "soc 2 certified" not in blob or "no such claim" in blob


def test_sample_proof_verifies(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    proof = json.loads((out / "sample-proof.json").read_text(encoding="utf-8"))
    assert verify_proof(proof_from_dict(proof))


def test_sample_report_is_privacy_safe(tmp_path: Path) -> None:
    out = build_pilot_package(tmp_path / "pilot")
    report = (out / "sample-report.html").read_text(encoding="utf-8")
    assert "example-org" not in report
    assert "password" not in report.lower()


def test_pilot_report_renders() -> None:
    report = build_pilot_report()
    assert "<h1>" in report
    assert find_forbidden_keys({"report": "ok"}) == []
