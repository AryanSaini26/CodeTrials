"""Batch 18: v3.3 change assurance documentation coverage."""

from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

DOCS: tuple[Path, ...] = (
    Path("docs/architecture/agentic-change-control.md"),
    Path("docs/architecture/agentic-change-assurance.md"),
    Path("docs/architecture/agentic-change-evidence-graph.md"),
    Path("docs/architecture/external-scanner-evidence-bridge.md"),
    Path("docs/architecture/change-policy-engine.md"),
    Path("docs/security/change-privacy-boundaries.md"),
    Path("docs/security/change-proof-model.md"),
    Path("docs/security/scanner-evidence-boundaries.md"),
    Path("docs/demo/change-control-demo-script.md"),
    Path("docs/engineering/v3.3-agentic-change-control-readiness.md"),
    Path("docs/engineering/v3.3-agentic-change-assurance-integration-map.md"),
    Path("docs/engineering/v3.3-agentic-change-assurance-readiness.md"),
)


def test_change_docs_exist_and_cover_positioning() -> None:
    joined = ""
    for relative in DOCS:
        path = REPO / relative
        assert path.is_file(), relative
        text = path.read_text(encoding="utf-8")
        assert "CodeTrials" in text
        joined += "\n" + text

    lower = joined.lower()
    assert "does not replace" in lower
    assert "scanner" in lower
    assert "source-free" in lower
    assert "evidence" in lower
    assert "proof" in lower
    assert "privacy" in lower
    assert "fake customer" in lower


def test_change_docs_do_not_make_fake_claims() -> None:
    joined = "\n".join((REPO / doc).read_text(encoding="utf-8").lower() for doc in DOCS)

    forbidden_claims = (
        "soc 2 compliant",
        "hipaa compliant",
        "fortune 500 customer",
        "production customer",
        "paid customer",
        "guarantees security",
    )
    for claim in forbidden_claims:
        assert claim not in joined
