"""Paid bilateral-pilot scope and design-partner workflow.

Defines the *CodeTrials External Agent Trust Pilot*: one agent vendor, one enterprise relying party,
GitHub as the primary protected surface, four to six weeks, paid. The scope, deliverables, and
design-partner workflow are structured data so they can be rendered deterministically and checked
for honesty. Pricing lives in :mod:`codetrials.commercial.pricing`; this module references it as a
hypothesis only.
"""

from __future__ import annotations

from codetrials.commercial.privacy import assert_commercial_public_asset

PILOT_NAME = "CodeTrials External Agent Trust Pilot"
PILOT_DURATION = "Four to six weeks"

PILOT_SCOPE: tuple[str, ...] = (
    "One AI-agent vendor",
    "One enterprise team",
    "One to five repositories",
    "GitHub as the primary protected surface",
    "Optional MCP integration",
    "Five to ten admission policies",
    "Assessment baseline",
    "Continuous-assurance objectives",
    "Assurance Passport issuance",
    "Signed decision receipts",
    "Final executive report",
    "Annual rollout proposal",
)

PILOT_DELIVERABLES: tuple[str, ...] = (
    "Security assessment",
    "Architecture review",
    "Agent and tool inventory",
    "Risk baseline",
    "Relying-party policies",
    "Assurance Passport",
    "Admission demo",
    "Decision receipts",
    "Remediation roadmap",
    "Security-review package",
    "Executive report",
    "Annual rollout proposal",
)

# The minimum sellable flow the pilot must demonstrate (already shippable in v4.2).
PILOT_SUCCESS_CRITERIA: tuple[str, ...] = (
    "A real external party installs the pilot appliance",
    "A real buyer understands the offer in ten minutes",
    "A real agent is evaluated against a real policy",
    "A real allow / require-approval / deny / insufficient-evidence decision is produced",
    "The signed decision receipt verifies offline",
)

DESIGN_PARTNER_WORKFLOW: tuple[str, ...] = (
    "Pair one committed agent vendor with one enterprise relying party",
    "Agree the wedge: external coding agent → enterprise GitHub",
    "Run the security assessment and set the continuous-assurance baseline",
    "Author five to ten relying-party admission policies with the enterprise",
    "Issue the Assurance Passport and run the admission demo end to end",
    "Deliver the executive report and the annual rollout proposal",
    "Confirm the budget owner and the renewal decision",
)


def pilot_scope() -> dict[str, object]:
    """Return the paid bilateral-pilot scope as a source-free structured summary."""
    from codetrials.commercial.pricing import PILOT_PRICE_HYPOTHESIS

    summary: dict[str, object] = {
        "schema_version": "1.0",
        "name": PILOT_NAME,
        "duration": PILOT_DURATION,
        "scope": list(PILOT_SCOPE),
        "deliverables": list(PILOT_DELIVERABLES),
        "success_criteria": list(PILOT_SUCCESS_CRITERIA),
        "design_partner_workflow": list(DESIGN_PARTNER_WORKFLOW),
        "price_hypothesis": PILOT_PRICE_HYPOTHESIS,
        "paid": True,
        "note": (
            "Do not run the full pilot for free. A reduced design-partner price is reasonable but "
            "it should still be paid — a free pilot produces low urgency and no proof of "
            "willingness to pay. Price is a hypothesis until a buyer pays."
        ),
        "label": "local_demo",
        "privacy": "source-free pilot scope; no fabricated customers or achieved revenue",
    }
    assert_commercial_public_asset(summary, source="pilot-scope.json")
    return summary


def pilot_scope_markdown() -> str:
    """Render the pilot scope as Markdown."""
    scope = "\n".join(f"- {item}" for item in PILOT_SCOPE)
    deliverables = "\n".join(f"- {item}" for item in PILOT_DELIVERABLES)
    success = "\n".join(f"- {item}" for item in PILOT_SUCCESS_CRITERIA)
    workflow = "\n".join(f"{i}. {step}" for i, step in enumerate(DESIGN_PARTNER_WORKFLOW, start=1))
    from codetrials.commercial.pricing import PILOT_PRICE_HYPOTHESIS

    text = (
        f"# {PILOT_NAME}\n\n"
        f"**Duration:** {PILOT_DURATION}. **Paid** (a reduced design-partner price is reasonable; "
        "it should still be paid).\n\n"
        "## Scope\n\n"
        f"{scope}\n\n"
        "## Deliverables\n\n"
        f"{deliverables}\n\n"
        "## Success criteria\n\n"
        f"{success}\n\n"
        "## Design-partner workflow\n\n"
        f"{workflow}\n\n"
        f"## Price hypothesis\n\n"
        f"{PILOT_PRICE_HYPOTHESIS} This is a planning hypothesis, not a quote.\n"
    )
    assert_commercial_public_asset(text, source="pilot-scope.md")
    return text
