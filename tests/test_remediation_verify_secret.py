"""Tests for the secret finding verifier (Phase 8). Fake secrets only."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.secret_broker import fake_secret_corpus
from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.verify_secret import secret_report_html, verify_secret_finding


def _secret_finding(path: str = ".env") -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_s", "source": "secret_scan", "source_finding_id": "aws-key",
        "category": "secret", "severity": "critical", "confidence": "high",
        "file_category": "secret", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": "secret detected", "created_at": "t",
        "raw_private_ref": f"{path}:1",
    })
    assert isinstance(f, Finding)
    return f


def test_fake_aws_key_confirmed(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        f"AWS_KEY={fake_secret_corpus()['cloud_key']}\n", encoding="utf-8"
    )
    proof = verify_secret_finding(_secret_finding(), tmp_path)
    assert proof.verification_status == "verified_exploitable"


def test_fake_github_token_confirmed(tmp_path: Path) -> None:
    (tmp_path / "config.py").write_text(
        f"TOKEN = '{fake_secret_corpus()['github_token']}'\n", encoding="utf-8"
    )
    proof = verify_secret_finding(_secret_finding("config.py"), tmp_path)
    assert proof.verification_status == "verified_exploitable"


def test_no_secret_is_false_positive(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("PORT=8080\n", encoding="utf-8")
    proof = verify_secret_finding(_secret_finding(), tmp_path)
    assert proof.verification_status == "false_positive_candidate"


def test_missing_file_is_false_positive(tmp_path: Path) -> None:
    proof = verify_secret_finding(_secret_finding(), tmp_path)
    assert proof.verification_status == "false_positive_candidate"


def test_no_repo_context(tmp_path: Path) -> None:
    proof = verify_secret_finding(_secret_finding(), None)
    assert proof.verification_status == "likely_exploitable"


def test_proof_has_no_secret_value(tmp_path: Path) -> None:
    secret = fake_secret_corpus()["cloud_key"]
    (tmp_path / ".env").write_text(f"AWS_KEY={secret}\n", encoding="utf-8")
    proof = verify_secret_finding(_secret_finding(), tmp_path)
    assert secret not in str(proof.to_dict())
    assert secret not in secret_report_html(proof)
