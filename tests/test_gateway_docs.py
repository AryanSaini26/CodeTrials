# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 33: docs existence."""

from __future__ import annotations

from pathlib import Path


def test_docs_exist() -> None:
    root = Path(__file__).resolve().parents[1]
    for rel in (
        "docs/engineering/v2.2-agent-access-gateway-integration-map.md",
        "docs/architecture/agent-access-gateway.md",
        "docs/architecture/gateway-policy-engine.md",
        "docs/architecture/gateway-credential-broker.md",
        "docs/architecture/gateway-dataflow-control.md",
        "docs/architecture/mcp-tool-proxy.md",
        "docs/security/gateway-threat-model.md",
        "docs/security/gateway-redaction-boundaries.md",
        "docs/security/gateway-permission-model.md",
        "docs/security/gateway-capability-attestation.md",
        "docs/security/gateway-kill-switch-and-quarantine.md",
        "docs/reliability/gateway-fixture-proxy.md",
        "docs/reliability/gateway-evidence-and-proof.md",
        "docs/integrations/gateway-mcp-integration.md",
        "docs/integrations/gateway-github-artifacts.md",
        "docs/demo/gateway-demo-script.md",
        "docs/engineering/v2.2-agent-access-gateway-readiness.md",
    ):
        assert (root / rel).is_file(), f"missing {rel}"


def test_integration_map_names_reuse() -> None:
    text = (Path(__file__).resolve().parents[1]
            / "docs/engineering/v2.2-agent-access-gateway-integration-map.md").read_text()
    assert "do-not-rebuild" in text.lower() or "do NOT rebuild" in text
    assert "find_forbidden_keys" in text
