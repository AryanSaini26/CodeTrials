"""Tests that the remediation documentation exists and is honest (Phase 33)."""

from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

_DOCS = (
    "docs/architecture/verified-remediation-factory.md",
    "docs/security/remediation-threat-model.md",
    "docs/security/exploitability-proof-format.md",
    "docs/security/remediation-proof-format.md",
    "docs/security/unsafe-ai-patch-detection.md",
    "docs/security/secret-remediation.md",
    "docs/security/dependency-remediation.md",
    "docs/security/code-vulnerability-remediation.md",
    "docs/integrations/codeql-sarif-import.md",
    "docs/integrations/semgrep-import.md",
    "docs/integrations/npm-pip-osv-import.md",
    "docs/integrations/github-remediation-pr.md",
    "docs/demo/remediation-demo-script.md",
    "docs/engineering/v1.4-verified-remediation-readiness.md",
    "docs/engineering/v1.4-verified-remediation-factory-integration-map.md",
)


def test_all_docs_exist() -> None:
    missing = [d for d in _DOCS if not (_ROOT / d).is_file()]
    assert not missing, missing


def test_docs_state_limitations_honestly() -> None:
    threat = (_ROOT / "docs/security/remediation-threat-model.md").read_text(encoding="utf-8")
    assert "Residual risk" in threat
    arch = (_ROOT / "docs/architecture/verified-remediation-factory.md").read_text(
        encoding="utf-8")
    assert "never auto-merges" in arch.lower()
    assert "never claims a patch is safe" in arch.lower()


def test_no_overclaim_of_exploitability() -> None:
    exp = (_ROOT / "docs/security/exploitability-proof-format.md").read_text(encoding="utf-8")
    assert "never claims exploitability it did not establish" in exp
