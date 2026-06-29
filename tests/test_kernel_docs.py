"""Tests that the kernel documentation exists and is honest (Phase 31)."""

from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

_DOCS = (
    "docs/architecture/agent-execution-kernel.md",
    "docs/architecture/execution-backends.md",
    "docs/security/kernel-threat-model.md",
    "docs/security/filesystem-broker.md",
    "docs/security/secret-broker.md",
    "docs/security/network-egress-broker.md",
    "docs/security/process-broker.md",
    "docs/security/seccomp-profile-generation.md",
    "docs/security/gvisor-backend.md",
    "docs/security/firecracker-backend.md",
    "docs/security/kernel-proof-format.md",
    "docs/security/kernel-redaction-boundaries.md",
    "docs/demo/kernel-demo-script.md",
    "docs/engineering/v1.3-agent-execution-kernel-readiness.md",
    "docs/engineering/v1.3-agent-execution-kernel-integration-map.md",
)


def test_all_docs_exist() -> None:
    missing = [d for d in _DOCS if not (_ROOT / d).is_file()]
    assert not missing, missing


def test_docs_state_limitations_honestly() -> None:
    threat = (_ROOT / "docs/security/kernel-threat-model.md").read_text(encoding="utf-8")
    assert "Residual risk" in threat
    backends = (_ROOT / "docs/architecture/execution-backends.md").read_text(encoding="utf-8")
    assert "experimental" in backends
    seccomp = (_ROOT / "docs/security/seccomp-profile-generation.md").read_text(encoding="utf-8")
    assert "Limitations" in seccomp


def test_redaction_doc_lists_forbidden_data() -> None:
    redaction = (_ROOT / "docs/security/kernel-redaction-boundaries.md").read_text(encoding="utf-8")
    assert "never in a public artifact" in redaction.lower()
    assert "hash" in redaction
