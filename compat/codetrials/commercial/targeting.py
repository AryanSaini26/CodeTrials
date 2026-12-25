"""Target profiles, discovery questions, outreach templates, and success thresholds.

To recruit design partners you need *criteria*, not a fabricated customer list. This module produces
target **profiles** (categories of agent vendors and enterprise buyers), discovery questions, honest
outreach templates, and the conversation-funnel thresholds from the Commercial Proof Program. It
never emits real or invented company names — the outreach templates leave a slot for the founder to
fill from their own research.
"""

from __future__ import annotations

from codetrials.commercial.privacy import assert_commercial_public_asset

# Categories of agent vendors worth targeting (profiles, not company names).
AGENT_VENDOR_PROFILES: tuple[str, ...] = (
    "AI code-review agents",
    "Coding assistants with autonomous actions",
    "DevOps agents",
    "QA agents",
    "MCP-based developer agents",
    "AI security agents",
    "Autonomous pull-request agents",
)

# Categories of enterprise buyers worth targeting (profiles, not company names).
ENTERPRISE_BUYER_PROFILES: tuple[str, ...] = (
    "AppSec leaders",
    "Platform-engineering leaders",
    "Developer-platform teams",
    "AI-governance leaders",
    "Security-architecture teams",
    "CISOs at companies testing coding agents",
    "Engineering leaders adopting GitHub-based agents",
)

BUYER_DISCOVERY_QUESTIONS: tuple[str, ...] = (
    "Which coding agents are being evaluated?",
    "What systems would they access?",
    "Who currently approves access?",
    "What evidence is required before access is granted?",
    "What actions must always require approval?",
    "Which actions should always be blocked?",
    "How often should agent posture be re-evaluated?",
    "Who owns the budget?",
    "What would make a four-week pilot successful?",
    "What would justify an annual contract?",
)

# Conversation-funnel thresholds (targets, not achieved results).
VENDOR_FUNNEL: tuple[tuple[str, int], ...] = (
    ("targeted conversations", 20),
    ("serious technical calls", 5),
    ("integration candidates", 2),
    ("committed design partner", 1),
)
BUYER_FUNNEL: tuple[tuple[str, int], ...] = (
    ("buyer conversations", 20),
    ("architecture reviews", 5),
    ("pilot-scope discussions", 3),
    ("paid pilot", 1),
)


def _vendor_outreach_template() -> str:
    return (
        "Subject: portable security-assurance credential for your agent\n\n"
        "Hi [name],\n\n"
        "We are building a portable, source-free security-assurance credential (an Assurance "
        "Passport) that helps your enterprise customers verify your agent before granting access "
        "to GitHub, MCP, or CI. We would like to run a structured security assessment of one "
        "deployment and produce a buyer-verifiable passport you can use in sales conversations. "
        "Would a 30-minute technical call be worthwhile?\n\n"
        "— [your name], CodeTrials\n"
    )


def _buyer_outreach_template() -> str:
    return (
        "Subject: policy-controlled admission for AI coding agents\n\n"
        "Hi [name],\n\n"
        "CodeTrials is a policy-controlled admission layer for AI coding agents. Before an agent "
        "accesses GitHub or MCP, CodeTrials verifies identity, authority, current security "
        "posture, and evidence freshness, then issues a signed allow / require-approval / deny / "
        "insufficient-evidence decision you can audit. If you are evaluating coding agents, would "
        "a short discovery call be useful?\n\n"
        "— [your name], CodeTrials\n"
    )


def targeting_plan() -> dict[str, object]:
    """Return the target profiles, discovery questions, and funnel thresholds (source-free)."""
    plan: dict[str, object] = {
        "schema_version": "1.0",
        "agent_vendor_profiles": list(AGENT_VENDOR_PROFILES),
        "enterprise_buyer_profiles": list(ENTERPRISE_BUYER_PROFILES),
        "buyer_discovery_questions": list(BUYER_DISCOVERY_QUESTIONS),
        "vendor_funnel_targets": [
            {"stage": stage, "target": target} for stage, target in VENDOR_FUNNEL],
        "buyer_funnel_targets": [
            {"stage": stage, "target": target} for stage, target in BUYER_FUNNEL],
        "vendor_outreach_template": _vendor_outreach_template(),
        "buyer_outreach_template": _buyer_outreach_template(),
        "note": (
            "These are profiles and templates, not a customer list. Populate real names from your "
            "own research; never present invented companies as prospects or customers."
        ),
        "label": "local_demo",
        "privacy": "source-free targeting profiles; no fabricated company names or customers",
    }
    assert_commercial_public_asset(plan, source="targeting.json")
    return plan


def target_list_template(kind: str, slots: int = 50) -> dict[str, object]:
    """Return an empty, honest target-list template with ``slots`` blanks to populate by hand."""
    normalized = kind if kind in ("vendor", "buyer") else "vendor"
    profiles = (AGENT_VENDOR_PROFILES if normalized == "vendor" else ENTERPRISE_BUYER_PROFILES)
    template: dict[str, object] = {
        "schema_version": "1.0",
        "kind": normalized,
        "profiles_to_source_from": list(profiles),
        "slots": [
            {"index": i + 1, "name": "", "profile": "", "status": "not_contacted"}
            for i in range(max(1, min(slots, 200)))
        ],
        "note": (
            "Populate names from your own research. This template ships empty on purpose — "
            "CodeTrials never fabricates prospects or customers."
        ),
        "label": "local_demo",
        "privacy": "source-free target-list template; ships empty, no invented company names",
    }
    assert_commercial_public_asset(template, source="target-list.json")
    return template
