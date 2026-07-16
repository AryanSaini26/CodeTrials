"""Commercial Proof asset generators.

Produces the source-free go-to-market assets for the Commercial Proof Program as structured data and
deterministic Markdown: the compressed positioning, the three-product ladder, buyer and agent-vendor
explainers, three- and ten-minute demo scripts, a paid bilateral-pilot scope, pricing *hypotheses*,
target *profiles* (never fabricated company names), discovery questions, outreach templates, a
metrics scaffold, decision gates, and the twelve execution trials.

Every renderer passes :func:`assert_commercial_public_asset` before returning, so no asset can leave
this module with a fabricated claim or an unlabelled money figure.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from codetrials.commercial.privacy import assert_commercial_public_asset

DISCLAIMER = (
    "All figures below are pricing hypotheses and illustrative models for planning only — not "
    "quotes, not achieved revenue, and not a promise. A price is a hypothesis until a real buyer "
    "pays."
)

POSITIONING = (
    "CodeTrials verifies AI coding agents before enterprises let them access repositories, MCP "
    "tools, CI, and internal developer systems."
)


@dataclass(frozen=True, slots=True)
class Product:
    name: str
    buyer_outcome: str
    command_hint: str


PRODUCT_LADDER: tuple[Product, ...] = (
    Product("Assessment", "Understand current AI-agent security risk", "codetrials assessment"),
    Product("Continuous Assurance",
            "Continuously prove the agreed security objectives are being met",
            "codetrials contract"),
    Product("Trust Exchange",
            "Admit or reject agents by identity, authority, and current security posture",
            "codetrials exchange"),
)

# The first initial wedge: an external coding agent requesting enterprise GitHub access.
WEDGE = "External coding agent accessing enterprise GitHub"

WEDGE_DECISIONS: tuple[tuple[str, str], ...] = (
    ("Read repository metadata", "allow"),
    ("Post a pull-request review", "require_approval"),
    ("Modify a GitHub Actions workflow", "deny"),
    ("Use an expired Assurance Passport", "insufficient_evidence"),
)

# What CodeTrials verifies before granting access, in order.
VERIFICATION_STEPS: tuple[str, ...] = (
    "Agent identity",
    "Delegated authority",
    "Requested capability",
    "MCP and tool posture",
    "Change-assurance posture",
    "Evidence freshness",
    "Continuous-assurance contract status",
    "Relying-party policy",
)


def one_page_overview() -> str:
    """Render the one-page overview that leads every sales conversation."""
    ladder = "\n".join(
        f"- **{product.name}** — {product.buyer_outcome}." for product in PRODUCT_LADDER)
    decisions = "\n".join(f"- {action} → `{outcome}`" for action, outcome in WEDGE_DECISIONS)
    text = (
        "# CodeTrials — one-page overview\n\n"
        f"{POSITIONING}\n\n"
        "## The three-product ladder\n\n"
        f"{ladder}\n\n"
        f"## First wedge: {WEDGE}\n\n"
        "Before an external coding agent is granted access to an enterprise repository, CodeTrials "
        "verifies identity, delegated authority, requested capability, MCP/tool posture, "
        "change-assurance posture, evidence freshness, continuous-assurance contract status, and "
        "the relying-party policy — then issues a signed allow / require-approval / deny / "
        "insufficient-evidence decision.\n\n"
        "### Example decisions\n\n"
        f"{decisions}\n\n"
        "Source-free by construction: decisions carry categories, buckets, hashes, reason codes, "
        "and signatures only. CodeTrials verifies existing credentials — it is not a new identity "
        "provider, certificate authority, OAuth replacement, or API gateway — and it never "
        "issues a “safe agent” score, a security guarantee, or a compliance certification.\n"
    )
    assert_commercial_public_asset(text, source="one-page-overview.md")
    return text


def agent_vendor_explainer() -> str:
    """Render the one-page explainer for an AI coding-agent vendor."""
    text = (
        "# For AI coding-agent vendors\n\n"
        "We are building a portable security-assurance credential that helps your enterprise "
        "customers verify your agent before granting access to GitHub, MCP, or CI. We run a "
        "structured security assessment and produce a buyer-verifiable **Assurance Passport** for "
        "one deployment.\n\n"
        "## What you receive\n\n"
        "- A security assessment of one agent deployment\n"
        "- A buyer-facing security report\n"
        "- A source-free Assurance Passport (categories, buckets, hashes, and signatures only)\n"
        "- A security-review package your customers' security teams can evaluate\n"
        "- Integration guidance and enterprise-pilot support\n"
        "- Evidence that can support future enterprise sales conversations\n\n"
        "## What it is not\n\n"
        "It is not a certification, a guarantee, or a compliance seal, and it never publishes your "
        "source, prompts, tool arguments, repository names, or secrets. The passport states "
        "current posture in source-free buckets, honestly, including uncertainty.\n"
    )
    assert_commercial_public_asset(text, source="agent-vendor-explainer.md")
    return text


def enterprise_buyer_explainer() -> str:
    """Render the one-page explainer for an enterprise relying party."""
    steps = "\n".join(f"{i}. {step}" for i, step in enumerate(VERIFICATION_STEPS, start=1))
    text = (
        "# For enterprise security & platform teams\n\n"
        "CodeTrials gives you a policy-controlled admission layer for AI coding agents. Before an "
        "agent accesses GitHub or MCP, CodeTrials verifies identity, authority, current security "
        "posture, and evidence freshness, then issues a signed decision you can audit.\n\n"
        "## What CodeTrials verifies\n\n"
        f"{steps}\n\n"
        "## You keep control\n\n"
        "You declare which capabilities are allowed, which always require human approval, and "
        "which are always denied. Every decision fails closed and produces a signed, independently "
        "verifiable receipt. CodeTrials verifies existing credentials — it is not a new identity "
        "provider, CA, OAuth replacement, or API gateway.\n"
    )
    assert_commercial_public_asset(text, source="enterprise-buyer-explainer.md")
    return text


def three_minute_demo_script() -> str:
    """Render the three-minute Trust Exchange demo script."""
    text = (
        "# Trust Exchange — three-minute demo\n\n"
        "Goal: show a buyer a signed admission decision for an external coding agent in under "
        "three minutes, entirely offline and source-free.\n\n"
        "1. **Frame (30s).** “An external coding agent wants access to your repo. Before you "
        "say yes, you want proof it is who it claims, was authorized, and is currently safe.”\n"
        "2. **Run the north-star demo (60s).** `codetrials exchange demo` — verify credential → "
        "normalize authority → mint Assurance Passport → admit `repository_read` on GitHub "
        "→ `allow` with a signed receipt.\n"
        "3. **Show a harder decision (30s).** `repository_write` → `require_approval`; "
        "`workflow_modify` → `deny`; expired passport → `insufficient_evidence`.\n"
        "4. **Prove it offline (30s).** `codetrials exchange verify` the receipt — no server, no "
        "network, source-free.\n"
        "5. **Close (30s).** “This is the admission check your GitHub app or CI controller "
        "calls. Want to run it on one of your repos for four weeks?”\n"
    )
    assert_commercial_public_asset(text, source="three-minute-demo.md")
    return text


def ten_minute_demo_script() -> str:
    """Render the ten-minute Trust Exchange demo script."""
    text = (
        "# Trust Exchange — ten-minute demo\n\n"
        "Goal: walk a technical buyer from assessment to admission to renewal evidence.\n\n"
        "1. **Assessment baseline (2m).** Show a source-free assessment report — current AI-agent "
        "security risk in categories and buckets.\n"
        "2. **Continuous assurance (2m).** `codetrials contract` — the agreed objectives, "
        "evaluated continuously, with a signed proof.\n"
        "3. **Passport (1m).** The Assurance Passport composes that evidence into a short-lived, "
        "signed posture — never a “safe agent” score.\n"
        "4. **Admission (2m).** `codetrials exchange demo` — the four decision outcomes against a "
        "relying-party policy, each with a signed receipt.\n"
        "5. **Enforcement & bypass (1m).** A Short-Lived Action Permit is enforced at the gateway; "
        "a missing permit is a detected bypass.\n"
        "6. **Attack suite (1m).** `codetrials exchange attack-suite` — eight adversarial "
        "scenarios, all blocked.\n"
        "7. **Renewal (1m).** The pilot ends with an executive report and an annual rollout "
        "proposal.\n"
    )
    assert_commercial_public_asset(text, source="ten-minute-demo.md")
    return text


def positioning_summary() -> dict[str, object]:
    """Return the compressed positioning as a source-free structured summary."""
    summary: dict[str, object] = {
        "schema_version": "1.0",
        "positioning": POSITIONING,
        "wedge": WEDGE,
        "product_ladder": [
            {"name": p.name, "buyer_outcome": p.buyer_outcome, "command": p.command_hint}
            for p in PRODUCT_LADDER
        ],
        "verification_steps": list(VERIFICATION_STEPS),
        "example_decisions": [
            {"action": action, "decision": outcome} for action, outcome in WEDGE_DECISIONS
        ],
        "lead_with": [
            "one clear outcome: verify AI coding agents before granting access",
            "one wedge: external agent → enterprise GitHub",
            "one signed decision a buyer can audit",
        ],
        "do_not_lead_with": [
            "every module name", "every CLI command", "every dashboard", "every SDK",
            "every benchmark", "every framework mapping", "the entire changelog",
        ],
        "label": "local_demo",
        "privacy": "source-free commercial positioning; no fabricated claims, no achieved revenue",
    }
    assert_commercial_public_asset(summary, source="positioning.json")
    return summary


def minimum_sellable_flow() -> Sequence[str]:
    """The minimum sellable Trust Exchange flow (already shippable in v4.2)."""
    return (
        "Fixture or test agent identity",
        "CodeTrials v4.1 assurance state",
        "Assurance Passport",
        "GitHub admission request",
        "Allow / require-approval / deny / insufficient-evidence",
        "Signed decision receipt",
    )
