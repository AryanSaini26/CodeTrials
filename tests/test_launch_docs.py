"""v3.0 Launch Kit documentation tests."""

from __future__ import annotations

from pathlib import Path

DOC_ROOT = Path(__file__).resolve().parents[1] / "docs"

LAUNCH_DOCS: tuple[str, ...] = (
    "architecture/design-partner-launch-kit.md",
    "architecture/ai-coding-agent-security-assessment.md",
    "sales/buyer-personas.md",
    "sales/discovery-guide.md",
    "sales/pilot-scope-template.md",
    "sales/mutual-action-plan.md",
    "sales/pricing-and-packaging.md",
    "sales/outreach-guide.md",
    "sales/demo-guide.md",
    "security/launch-privacy-boundaries.md",
    "engineering/v3.0-design-partner-launch-kit-readiness.md",
)


def test_launch_docs_exist_and_cover_required_audiences() -> None:
    combined = ""
    for relative in LAUNCH_DOCS:
        path = DOC_ROOT / relative
        assert path.is_file(), relative
        text = path.read_text(encoding="utf-8")
        assert "Launch" in text or "AI Coding Agent Security Assessment" in text
        combined += text + "\n"

    for required in (
        "source-free",
        "design-partner",
        "AI Coding Agent Security Assessment",
        "buyer",
        "privacy",
        "demo",
        "readiness",
    ):
        assert required in combined


def test_launch_docs_do_not_make_fake_buyer_claims() -> None:
    combined = "\n".join(
        (DOC_ROOT / relative).read_text(encoding="utf-8").lower()
        for relative in LAUNCH_DOCS
    )

    for forbidden in (
        "guaranteed roi",
        "guaranteed revenue",
        "customer approved",
        "production deployment succeeded",
        "production rollout succeeded",
        "compliance certified",
        "audit approved",
        "saved millions",
        "trusted by fortune 500",
    ):
        assert forbidden not in combined
