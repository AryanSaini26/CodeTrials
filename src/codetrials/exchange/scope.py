"""v4.3 scope guard — keep the External Agent Trust Pilot Runtime narrow and honest.

v4.3 is a bilateral pilot runtime, not a horizontal platform. This guard rejects text or artifacts
that mis-position CodeTrials as something it is deliberately not (an IAM provider, OAuth
replacement, certificate authority, public registry, generic gateway, security guarantee, compliance
certification, universal safe-agent score, or hosted SaaS) and rejects any claim that v4.3 is
commercially proven without explicit human evidence. It composes the commercial honesty guard so a
fabricated customer/revenue/testimonial claim is also rejected. Fails closed.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from codetrials.commercial.privacy import FABRICATED_CLAIM_SUBSTRINGS


def _phrase_present(phrase: str, text: str) -> bool:
    """Word-boundary-aware phrase match (so, e.g., "generic gateway" ignores substrings)."""
    left = r"(?<!\w)" if phrase[:1].isalnum() else ""
    right = r"(?!\w)" if phrase[-1:].isalnum() else ""
    return re.search(left + re.escape(phrase) + right, text) is not None

# Phrases that mis-scope v4.3 into something it explicitly is not. Word-boundary matched.
OUT_OF_SCOPE_CLAIMS: tuple[str, ...] = (
    "identity provider",
    "iam provider",
    "oauth replacement",
    "replaces oauth",
    "replaces oidc",
    "replaces okta",
    "replaces entra",
    "replaces spiffe",
    "certificate authority",
    "public agent registry",
    "global registry",
    "generic api gateway",
    "generic gateway",
    "guarantees security",
    "security guarantee",
    "compliance certification",
    "certified compliant",
    "safe agent score",
    "safe-agent score",
    "universal agent score",
    "hosted saas",
    "multi-tenant saas",
    "commercially proven",
    "proven in production",
)


@dataclass(frozen=True, slots=True)
class ScopeViolation:
    category: str
    claim: str

    def to_public_dict(self) -> dict[str, object]:
        return {"category": self.category, "claim": self.claim}


def scope_violations(payload: object) -> list[ScopeViolation]:
    """Return every out-of-scope or fabricated claim in text or a structured artifact."""
    text = payload if isinstance(payload, str) else json.dumps(payload, sort_keys=True, default=str)
    lowered = text.lower()
    violations: list[ScopeViolation] = []
    for claim in OUT_OF_SCOPE_CLAIMS:
        if _phrase_present(claim, lowered):
            violations.append(ScopeViolation("out_of_scope_positioning", claim))
    for claim in FABRICATED_CLAIM_SUBSTRINGS:
        if _phrase_present(claim, lowered):
            violations.append(ScopeViolation("fabricated_commercial_claim", claim))
    return violations


def assert_in_scope(payload: object, *, source: str) -> None:
    """Reject out-of-scope positioning and fabricated claims. Fails closed."""
    violations = scope_violations(payload)
    if violations:
        detail = ", ".join(f"{v.category}:{v.claim}" for v in violations)
        raise ValueError(f"{source}: v4.3 scope violation rejected: {detail}")


def is_in_scope(payload: object) -> bool:
    return not scope_violations(payload)


# The one-line, in-scope positioning for v4.3.
V43_POSITIONING = (
    "CodeTrials v4.3 is a bilateral External Agent Trust Pilot Runtime: a vendor issues a "
    "public-key-signed Assurance Passport and an independent enterprise verifies it and admits, "
    "refuses, or requires approval for a specific GitHub or MCP action — with no shared signing "
    "secret. It verifies existing identity and authority; it does not replace them."
)

# What v4.3 deliberately does not build (documented so the guard's intent is explicit).
V43_NON_GOALS: tuple[str, ...] = (
    "a new vulnerability scanner or detector",
    "a universal agent score",
    "a compliance certification system",
    "a replacement for OAuth, OIDC, MCP authorization, Entra, Okta, or SPIFFE",
    "a certificate authority",
    "a global public agent registry",
    "a generic API gateway",
    "a blockchain",
    "a billing system",
    "a broad hosted multi-tenant SaaS",
    "a full A2A runtime",
    "a marketplace",
    "autonomous remediation",
    "another broad dashboard unrelated to the pilot",
    "fabricated customers, calls, pilots, revenue, ROI, savings, testimonials, or production usage",
)


def scope_summary() -> dict[str, object]:
    """Return the in-scope positioning and non-goals as a source-free structured summary."""
    summary: dict[str, object] = {
        "schema_version": "1.0",
        "release": "v4.3 External Agent Trust Pilot Runtime",
        "positioning": V43_POSITIONING,
        "non_goals": list(V43_NON_GOALS),
        "commercial_note": (
            "Commercial proof is separate from technical readiness and requires explicit human "
            "evidence; v4.3 is never auto-declared commercially proven."
        ),
        "label": "local_demo",
    }
    assert_in_scope(_scope_text(summary), source="scope-summary.json")
    return summary


def _scope_text(summary: dict[str, object]) -> str:
    # Only the positioning must itself stay in scope; the non-goals and commercial note deliberately
    # name what v4.3 is NOT (e.g. "never ... proven"), so scanning them would false-positive.
    return str(summary.get("positioning", ""))
