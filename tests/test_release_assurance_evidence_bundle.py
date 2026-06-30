# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Tests for the release evidence bundle (Phase 17)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from codetrials.release_assurance.attestation import build_release_attestation
from codetrials.release_assurance.evidence import (
    BundleError,
    build_release_evidence_bundle,
    verify_release_evidence_bundle,
)
from codetrials.release_assurance.store import init_layout, save_latest

_CAND: dict[str, object] = {"release_candidate_id": "ctrel_x", "evidence_context_hash": "h"}
_GATE: dict[str, object] = {"decision": "release_allowed_with_monitoring", "reason_codes": []}


def _seed(repo: Path) -> None:
    init_layout(repo)
    save_latest(repo, "release-candidate.json", _CAND)
    save_latest(repo, "collected-evidence.json", {"items": []})
    save_latest(repo, "risk-profile.json", {"overall_risk": "high"})
    save_latest(repo, "gate-result.json", _GATE)
    attestation = build_release_attestation(
        candidate=_CAND, evidence={"items": []}, risk_profile={"overall_risk": "high"},
        blast_radius=None, plan=None, gate_result=_GATE, monitor_pack=None,
        outcome=None, rollback_plan=None,
    )
    save_latest(repo, "release-attestation.json", attestation.to_dict())


def test_build_and_verify(tmp_path: Path) -> None:
    _seed(tmp_path)
    bundle = build_release_evidence_bundle(tmp_path, tmp_path / "bundle.zip")
    result = verify_release_evidence_bundle(bundle)
    assert result.verified is True
    assert result.attestation_verified is True
    assert result.members_checked >= 4


def test_build_requires_attestation(tmp_path: Path) -> None:
    init_layout(tmp_path)
    save_latest(tmp_path, "release-candidate.json", _CAND)
    with pytest.raises(BundleError, match="attestation"):
        build_release_evidence_bundle(tmp_path, tmp_path / "b.zip")


def test_tampered_member_fails(tmp_path: Path) -> None:
    _seed(tmp_path)
    bundle = build_release_evidence_bundle(tmp_path, tmp_path / "bundle.zip")
    # Rewrite a member so its hash no longer matches the manifest.
    contents: dict[str, bytes] = {}
    with zipfile.ZipFile(bundle, "r") as archive:
        for name in archive.namelist():
            contents[name] = archive.read(name)
    contents["risk-profile.json"] = b'{"overall_risk": "low"}\n'
    with zipfile.ZipFile(bundle, "w") as archive:
        for name, data in contents.items():
            archive.writestr(name, data)
    result = verify_release_evidence_bundle(bundle)
    assert result.verified is False
    assert any("hash mismatch" in p for p in result.problems)


def test_missing_member_fails(tmp_path: Path) -> None:
    _seed(tmp_path)
    bundle = build_release_evidence_bundle(tmp_path, tmp_path / "bundle.zip")
    contents: dict[str, bytes] = {}
    with zipfile.ZipFile(bundle, "r") as archive:
        for name in archive.namelist():
            if name != "risk-profile.json":
                contents[name] = archive.read(name)
    with zipfile.ZipFile(bundle, "w") as archive:
        for name, data in contents.items():
            archive.writestr(name, data)
    result = verify_release_evidence_bundle(bundle)
    assert result.verified is False


def test_public_safe(tmp_path: Path) -> None:
    _seed(tmp_path)
    bundle = build_release_evidence_bundle(tmp_path, tmp_path / "bundle.zip")
    with zipfile.ZipFile(bundle, "r") as archive:
        readme = archive.read("README.md").decode("utf-8")
    assert "public-safe" in readme.lower()
    assert "https://" not in readme
