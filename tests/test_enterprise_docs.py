# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 26: enterprise documentation exists and does not overclaim."""

from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

_DOCS = (
    "docs/architecture/enterprise-agent-security-gateway.md",
    "docs/architecture/enterprise-deployment-model.md",
    "docs/integrations/github-app-integration.md",
    "docs/integrations/mcp-gateway-integration.md",
    "docs/integrations/github-actions-integration.md",
    "docs/integrations/secrets-broker-fixture.md",
    "docs/security/enterprise-gateway-threat-model.md",
    "docs/security/enterprise-privacy-boundaries.md",
    "docs/security/enterprise-audit-log.md",
    "docs/security/enterprise-policy-profiles.md",
    "docs/deployment/docker-compose.md",
    "docs/deployment/helm.md",
    "docs/demo/enterprise-gateway-demo-script.md",
    "docs/engineering/v2.3-enterprise-gateway-readiness.md",
)


def test_all_docs_exist() -> None:
    for rel in _DOCS:
        path = _ROOT / rel
        assert path.is_file(), rel
        assert len(path.read_text(encoding="utf-8")) > 200, rel


def test_docs_do_not_overclaim() -> None:
    for rel in _DOCS:
        text = (_ROOT / rel).read_text(encoding="utf-8").lower()
        assert "soc 2 certified" not in text
        assert "production ready" not in text


def test_threat_model_and_privacy_present() -> None:
    threat = (_ROOT / "docs/security/enterprise-gateway-threat-model.md").read_text("utf-8")
    privacy = (_ROOT / "docs/security/enterprise-privacy-boundaries.md").read_text("utf-8")
    assert "data-flow" in threat.lower()
    assert "find_forbidden_keys" in privacy
