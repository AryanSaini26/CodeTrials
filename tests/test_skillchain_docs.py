# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 33: docs existence."""

from __future__ import annotations

from pathlib import Path


def test_docs_exist() -> None:
    root = Path(__file__).resolve().parents[1]
    for rel in (
        "docs/engineering/v2.1-verified-agent-skillchain-integration-map.md",
        "docs/architecture/verified-agent-skillchain-registry.md",
        "docs/architecture/skillchain-package-format.md",
        "docs/architecture/skillchain-registry-model.md",
        "docs/architecture/skill-bom-format.md",
        "docs/security/skillchain-threat-model.md",
        "docs/security/skillchain-redaction-boundaries.md",
        "docs/security/skillchain-permission-model.md",
        "docs/security/skillchain-signing-and-provenance.md",
        "docs/security/skillchain-advisories-and-revocation.md",
        "docs/reliability/skillchain-conformance-checks.md",
        "docs/reliability/skillchain-compatibility-checks.md",
        "docs/reliability/skillchain-sandbox-validation.md",
        "docs/integrations/skillchain-mcp-a2a-interop.md",
        "docs/integrations/skillchain-cross-agent-export.md",
        "docs/demo/skillchain-demo-script.md",
        "docs/engineering/v2.1-skillchain-readiness.md",
    ):
        assert (root / rel).is_file(), f"missing {rel}"
