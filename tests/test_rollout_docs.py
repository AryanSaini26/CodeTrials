# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 31: v1.9 docs exist and avoid overclaiming productivity/ROI."""

from __future__ import annotations

from pathlib import Path

_DOCS = (
    "docs/architecture/agentops-rollout-intelligence.md",
    "docs/architecture/agent-rollout-evidence-model.md",
    "docs/architecture/agent-census.md",
    "docs/reliability/adoption-retention-analysis.md",
    "docs/reliability/value-proxy-methodology.md",
    "docs/reliability/review-burden-analysis.md",
    "docs/finops/agent-finops-policy.md",
    "docs/finops/agent-cost-buckets.md",
    "docs/security/rollout-threat-model.md",
    "docs/security/rollout-redaction-boundaries.md",
    "docs/security/rollout-proof-format.md",
    "docs/governance/safe-delegation-matrix.md",
    "docs/governance/policy-compliance-analysis.md",
    "docs/demo/rollout-demo-script.md",
    "docs/engineering/v1.9-agentops-rollout-readiness.md",
)


def test_docs_exist() -> None:
    for rel in _DOCS:
        assert Path(rel).is_file(), rel


def test_redaction_doc_markers() -> None:
    text = Path("docs/security/rollout-redaction-boundaries.md").read_text(encoding="utf-8")
    assert "aggregate-only" in text
    assert "find_forbidden_keys" in text
    assert "individual" in text


def test_value_doc_avoids_exact_roi_claim() -> None:
    text = Path("docs/reliability/value-proxy-methodology.md").read_text(encoding="utf-8").lower()
    assert "proxy" in text
    assert "does" in text and "not" in text and "roi" in text
