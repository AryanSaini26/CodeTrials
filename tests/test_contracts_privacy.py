# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false
"""Batch 8: Contracts security/privacy hardening + docs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.contracts.privacy import (
    assert_contract_public_artifact,
    check_public_artifact_tree,
    contained_output_path,
    find_raw_contract_keys,
)

_REPO = Path(__file__).resolve().parents[1]


def _rejected(payload: object) -> bool:
    try:
        assert_contract_public_artifact(payload, source="test")
    except ValueError:
        return True
    return False


@pytest.mark.parametrize("payload", [
    {"source_code": "x"},
    {"diff": "y"},
    {"prompt": "z"},
    {"log": "l"},
    {"scanner_payload": {"raw": 1}},
    {"repo_name": "org/repo"},
    {"url": "https://internal.example.com"},
    {"employee_name": "Jane"},
    {"customer_name": "Acme"},
    {"email": "a@b.com"},
    {"token": "s3cr3t"},
    {"private_key": "-----BEGIN"},
    {"review_note": "raw note"},
    {"file_path": "/etc/passwd"},
])
def test_raw_and_private_keys_rejected(payload: dict[str, object]) -> None:
    assert find_raw_contract_keys(payload) != [] or _rejected(payload)


@pytest.mark.parametrize("claim", [
    "guarantees security",
    "certified compliant",
    "automatically fixes all issues",
    "replaces SIEM",
    "replaces IAM",
    "production-proven",
    "customer-validated",
    "ROI of 300%",
    "saved $1,000,000",
    "incident prevented",
])
def test_fake_claims_rejected(claim: str) -> None:
    assert _rejected({"marketing": claim})


@pytest.mark.parametrize("text", [
    "ghp_0123456789abcdef", "xoxb-1-2-abc", "-----BEGIN PRIVATE KEY-----",
    "https://internal.example.com", "arn:aws:iam::123456789012:role/x"])
def test_substrings_and_patterns_rejected(text: str) -> None:
    assert _rejected({"note": text})


def test_safe_artifact_passes() -> None:
    safe = {"schema_version": "1.0", "contract_status": "healthy", "artifact_hash": "abc",
            "objective_id": "CT-AUTH-001", "reason_codes": ["CONTRACT_OBJECTIVE_MET"]}
    assert_contract_public_artifact(safe, source="safe.json")


def test_path_containment(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    assert contained_output_path(root, root / "a.json") == (root / "a.json").resolve()
    with pytest.raises(ValueError):
        contained_output_path(root, tmp_path / "escape.json")
    link = root / "link"
    link.symlink_to(tmp_path)
    with pytest.raises(ValueError):
        contained_output_path(root, link / "x.json")


def test_tree_scanner_flags_violation(tmp_path: Path) -> None:
    (tmp_path / "clean.json").write_text(json.dumps({"contract_status": "healthy"}),
                                         encoding="utf-8")
    assert check_public_artifact_tree(tmp_path).status == "passed"
    (tmp_path / "leak.json").write_text(json.dumps({"repo_name": "org/repo"}), encoding="utf-8")
    assert check_public_artifact_tree(tmp_path).status == "failed"


def _doc(rel: str) -> str:
    path = _REPO / rel
    assert path.is_file(), rel
    return " ".join(path.read_text(encoding="utf-8").lower().split())


def test_docs_positioning() -> None:
    arch = _doc("docs/architecture/continuous-assurance-contracts.md")
    assert "not a new detector" in arch
    for step in ("contract", "compile", "run", "results", "proof", "renew"):
        assert step in arch, step
    privacy = _doc("docs/security/assurance-contract-privacy-boundaries.md")
    assert "source-free" in privacy and "threat model" in privacy
    proof = _doc("docs/security/assurance-proof-model.md")
    assert "not global runtime safety" in proof
    assert "no network connection" in proof
    offer = _doc("docs/sales/continuous-assurance-offer.md")
    assert "never per-seat pricing" in offer or "not per-seat" in offer
    demo = _doc("docs/demo/continuous-assurance-demo-script.md")
    assert "local_demo" in demo and "no external calls" in demo
    for banned in ("ghp_", "xoxb-", "hooks.slack.com"):
        assert banned not in demo, banned
    readiness = _doc("docs/engineering/v4.1-assurance-contracts-readiness.md")
    assert "never runs a background daemon" in readiness
