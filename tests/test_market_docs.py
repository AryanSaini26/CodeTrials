"""Public Launch Surface documentation tests."""

from __future__ import annotations

from pathlib import Path

MARKET_DOCS: tuple[str, ...] = (
    "docs/market/public-launch-surface.md",
    "docs/market/landing-page-guide.md",
    "docs/market/demo-site-guide.md",
    "docs/market/founder-led-sales-pipeline.md",
    "docs/market/demo-request-schema.md",
    "docs/market/sales-call-workflow.md",
    "docs/market/pilot-conversion-workflow.md",
    "docs/market/public-asset-validation.md",
    "docs/market/launch-checklist.md",
    "docs/security/market-privacy-boundaries.md",
    "docs/engineering/v3.1-public-launch-surface-readiness.md",
)


def test_market_docs_exist_and_describe_public_launch_surface() -> None:
    for relative in MARKET_DOCS:
        text = Path(relative).read_text(encoding="utf-8")

        assert "CodeTrials" in text
        assert "source-free" in text.lower() or "source free" in text.lower()


def test_market_docs_avoid_unsupported_public_claims() -> None:
    text = "\n".join(Path(relative).read_text(encoding="utf-8") for relative in MARKET_DOCS).lower()

    for forbidden in (
        "trusted by",
        "customers include",
        "customer logos",
        "guaranteed roi",
        "soc 2 certified",
        "iso certified",
        "auditor approved",
        "testimonial:",
    ):
        assert forbidden not in text
