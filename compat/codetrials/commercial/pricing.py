"""Pricing hypotheses and illustrative revenue models.

Everything here is a planning hypothesis, never a quote or an achieved result. The honesty guard in
:mod:`codetrials.commercial.privacy` requires every dollar figure to sit next to a hypothesis
marker, so these strings deliberately carry the words "hypothesis", "illustrative", or "target".
The point of the models is to size the opportunity and set decision gates, not to claim revenue.
"""

from __future__ import annotations

from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset

# Pilot and annual price hypotheses (planning ranges only).
PILOT_PRICE_HYPOTHESIS = "Pilot price hypothesis: a range of $25,000 to $50,000."
ANNUAL_PRICE_HYPOTHESIS = "Annual price hypothesis: a range of $100,000 to $200,000."

ANNUAL_PACKAGE: tuple[str, ...] = (
    "Continuous Assurance Contract",
    "Weekly posture evaluation",
    "Assurance Passport issuance",
    "GitHub admission policy",
    "MCP and CI expansion options",
    "Monthly technical report",
    "Quarterly executive review",
    "Signed evidence packages",
    "Policy and scope updates",
    "Security-review refresh",
    "Support",
)


def revenue_models() -> dict[str, object]:
    """Return the three illustrative paths to $1M and the growth stages, as hypotheses only."""
    models: dict[str, object] = {
        "schema_version": "1.0",
        "disclaimer": (
            "Illustrative models for planning only — not quotes, not achieved revenue, not a "
            "promise. Every figure is a hypothesis. A price is a hypothesis until a buyer pays."
        ),
        "paths_to_one_million": [
            {
                "name": "Model A — pilot-to-platform",
                "assumptions": [
                    "8 pilots at a $35,000 target = $280,000 (illustrative)",
                    "6 annual contracts at a $125,000 target = $750,000 (illustrative)",
                ],
                "illustrative_total": "about $1.03M (illustrative)",
            },
            {
                "name": "Model B — enterprise-first",
                "assumptions": [
                    "5 annual contracts at a $200,000 target = $1M ARR (illustrative)",
                ],
                "illustrative_total": "about $1M ARR (illustrative)",
            },
            {
                "name": "Model C — partner-led",
                "assumptions": [
                    "4 partners x 3 customers x a $100,000 target = $1.2M ARR (illustrative)",
                ],
                "illustrative_total": "about $1.2M ARR (illustrative)",
            },
        ],
        "customers_needed_hypothesis": "5 to 15 serious enterprise customers (target, not a claim)",
        "growth_stages": [
            "Assess agents",
            "Continuously verify them",
            "Enterprises require a compatible Assurance Passport before granting access",
            "Vendors maintain their passport because it helps them sell",
            "Partners assess and onboard more vendors",
            "A network of trusted issuers and relying parties develops",
        ],
        "ten_million_hypothesis": (
            "Illustrative only: 50 relying parties at a $150,000 target (~$7.5M) plus 50 vendors "
            "at a $50,000 issuer-package target (~$2.5M) ≈ $10M ARR. A hypothesis, not a "
            "projection of actual results."
        ),
        "label": "local_demo",
        "privacy": "source-free pricing hypotheses; no achieved revenue, savings, or ROI claims",
    }
    assert_commercial_public_asset(models, source="revenue-models.json")
    return models


def pricing_markdown() -> str:
    """Render the pricing hypotheses and models as Markdown."""
    models = revenue_models()
    package = "\n".join(f"- {item}" for item in ANNUAL_PACKAGE)
    path_blocks: list[str] = []
    for entry in _as_list(models["paths_to_one_million"]):
        model = cast("dict[str, object]", entry) if isinstance(entry, dict) else {}
        assumptions = "\n".join(f"- {a}" for a in _as_list(model.get("assumptions")))
        total = model.get("illustrative_total", "")
        path_blocks.append(f"### {model.get('name', '')}\n\n{assumptions}\n\n{total}")
    paths = "\n\n".join(path_blocks)
    text = (
        "# CodeTrials — pricing hypotheses\n\n"
        f"{models['disclaimer']}\n\n"
        "## Pilot\n\n"
        f"{PILOT_PRICE_HYPOTHESIS}\n\n"
        "## Annual contract\n\n"
        f"{ANNUAL_PRICE_HYPOTHESIS} The annual package is a planning hypothesis and includes:\n\n"
        f"{package}\n\n"
        "This price hypothesis is plausible only when CodeTrials protects a meaningful enterprise "
        "workflow — control of external AI-agent access plus continuous security evidence plus "
        "reduced manual security-review work plus auditable admission decisions. Not for a "
        "dashboard.\n\n"
        "## Illustrative paths to $1M\n\n"
        f"{paths}\n\n"
        f"## Illustrative path beyond $10M\n\n"
        f"{models['ten_million_hypothesis']}\n"
    )
    assert_commercial_public_asset(text, source="pricing.md")
    return text


def _as_list(value: object) -> list[object]:
    return cast("list[object]", value) if isinstance(value, list) else []
