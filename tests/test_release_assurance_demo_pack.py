"""Tests for the release assurance demo pack generator (Phase 30)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.release_assurance.attestation import (
    attestation_from_dict,
    verify_release_attestation,
)
from codetrials.release_assurance.demo_pack import DemoPackError, generate_demo_pack
from codetrials.release_assurance.evidence import verify_release_evidence_bundle


def test_generate_payment_demo_pack(tmp_path: Path) -> None:
    out = generate_demo_pack("ai-payment-regression", tmp_path / "pack")
    for name in ("README.md", "01-release-candidate.json", "06-gate-result.json",
                 "08-release-attestation.json", "10-release-outcome.json",
                 "13-release-evidence-bundle.zip", "14-pr-comment.md", "architecture.md"):
        assert (out / name).is_file(), name


def test_attestation_in_pack_verifies(tmp_path: Path) -> None:
    out = generate_demo_pack("ai-payment-regression", tmp_path / "pack")
    raw = json.loads((out / "08-release-attestation.json").read_text(encoding="utf-8"))
    assert verify_release_attestation(attestation_from_dict(raw)) is True


def test_evidence_bundle_verifies(tmp_path: Path) -> None:
    out = generate_demo_pack("ai-payment-regression", tmp_path / "pack")
    result = verify_release_evidence_bundle(out / "13-release-evidence-bundle.zip")
    assert result.verified is True


def test_unsafe_outcome_for_regression(tmp_path: Path) -> None:
    out = generate_demo_pack("ai-payment-regression", tmp_path / "pack")
    outcome = json.loads((out / "10-release-outcome.json").read_text(encoding="utf-8"))
    assert outcome["decision"] == "release_outcome_unsafe"


def test_unknown_scenario(tmp_path: Path) -> None:
    with pytest.raises(DemoPackError, match="unknown scenario"):
        generate_demo_pack("nope", tmp_path / "x")


def test_public_safe(tmp_path: Path) -> None:
    out = generate_demo_pack("ai-payment-regression", tmp_path / "pack")
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "public-safe" in readme
    blob = (out / "02-collected-evidence.json").read_text(encoding="utf-8")
    for forbidden in ("/users/", "pr_body", "https://", "customer"):
        assert forbidden not in blob
