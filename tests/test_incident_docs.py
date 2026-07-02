from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DOCS = (
    "docs/architecture/ai-change-incident-forensics.md",
    "docs/architecture/incident-causal-evidence-graph.md",
    "docs/reliability/incident-timeline-format.md",
    "docs/reliability/ai-change-attribution-model.md",
    "docs/reliability/recovery-plan-format.md",
    "docs/reliability/recovery-verification.md",
    "docs/reliability/blameless-postmortem-generation.md",
    "docs/security/incident-redaction-boundaries.md",
    "docs/security/incident-proof-format.md",
    "docs/integrations/incident-provider-fixtures.md",
    "docs/integrations/observability-correlation.md",
    "docs/demo/incident-forensics-demo-script.md",
    "docs/engineering/v1.7-ai-change-incident-forensics-readiness.md",
)


def test_incident_docs_exist_and_name_boundaries() -> None:
    combined = ""
    for relative in DOCS:
        path = ROOT / relative
        assert path.is_file(), relative
        text = path.read_text(encoding="utf-8")
        assert "public-safe" in text.lower() or "private" in text.lower()
        combined += "\n" + text.lower()

    assert "not a production root-cause proof" in combined
    assert "codeTrials never executes".lower() in combined
    assert "customer data" in combined
    assert "secrets" in combined


def test_incident_docs_do_not_overclaim() -> None:
    combined = "\n".join((ROOT / relative).read_text(encoding="utf-8").lower()
                         for relative in DOCS)
    forbidden_claims = (
        "guarantees root cause",
        "automatically rolls back production",
        "proves customer impact",
        "replaces production monitoring",
        "stores raw logs",
    )
    for claim in forbidden_claims:
        assert claim not in combined
