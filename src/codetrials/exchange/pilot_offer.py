"""External Agent Trust Pilot offer, MAP, and decision gates (v4.3, Trials 046-047).

Produces the narrow, honest go-to-market artifacts for a *single* bilateral pilot: one vendor, one
enterprise, one protected action. It reuses the commercial honesty guard (no fabricated customers,
logos, testimonials, or achieved revenue; every money figure is a labelled hypothesis) and the v4.3
scope guard (no IdP/CA/OAuth-replacement/registry/gateway/guarantee mis-positioning). The mutual
action plan and success criteria separate *technical* criteria (checkable now) from *commercial*
criteria that start empty and can never be generated as completed — human legal review is listed as
required before commercial use.
"""

from __future__ import annotations

from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.exchange.scope import assert_in_scope

PILOT_NAME = "CodeTrials External Agent Trust Pilot"


def pilot_offer() -> dict[str, object]:
    """The narrow bilateral-pilot offer (one vendor, one enterprise, one protected action)."""
    offer: dict[str, object] = {
        "schema_version": "1.0",
        "name": PILOT_NAME,
        "vendor_explainer": (
            "We issue a portable, public-key-signed Assurance Passport for one of your agent "
            "deployments so an enterprise can verify it before granting GitHub or MCP access, "
            "no shared secret."
        ),
        "enterprise_explainer": (
            "Before an external agent accesses one of your repositories or MCP tools, you verify a "
            "signed passport with the vendor's public key and admit, refuse, or require approval "
            "for that specific action, with a signed Decision Receipt you can audit offline."
        ),
        "scope": [
            "one AI-agent vendor", "one enterprise relying party", "one protected action to start",
            "GitHub as the primary surface (optional MCP)", "public-key trust, no shared secret"],
        "roles_and_responsibilities": [
            "vendor: run the assessment, mint the passport, publish public metadata",
            "enterprise: author the relying-party policy, import the trust bundle, run admission",
            "CodeTrials: provide the runtime, appliance, and security-review package"],
        "integration_prerequisites": [
            "a vendor Ed25519 signing key (development/pilot)",
            "an enterprise trust bundle and relying-party policy",
            "a GitHub app or MCP proxy enforcement point"],
        "security_boundaries": [
            "source-free artifacts only", "no shared signing secret across organizations",
            "external mutation dry-run and confirm-gated", "fail closed everywhere"],
        "timeline_hypothesis": "Timeline hypothesis: a four-to-six-week pilot (planning only).",
        "pricing_hypothesis": "Pricing hypothesis: a range, not a quote — a price is a hypothesis "
                              "until a real buyer pays.",
        "exclusions": [
            "not an identity provider, certificate authority, OAuth replacement, or gateway",
            "no security guarantee, compliance certification, or safe-agent score"],
        "end_of_pilot_decision": "purchase, renew, pivot, or stop",
        "renewal_options": ["continuous assurance", "additional protected surfaces (CI, internal)"],
        "requires_human_legal_review": True,
        "label": "local_demo",
    }
    assert_in_scope(offer["enterprise_explainer"], source="pilot-offer.json")
    assert_commercial_public_asset(offer, source="pilot-offer.json")
    return offer


# Mutual action plan stages (Ticket 047).
_MAP_STAGES: tuple[str, ...] = (
    "commercial_qualification", "technical_scoping", "security_review", "vendor_setup",
    "enterprise_setup", "trusted_path_validation", "refusal_validation", "revocation_validation",
    "continuous_assurance_period", "executive_review", "decision")

_TECHNICAL_CRITERIA: tuple[str, ...] = (
    "independent_public_key_verification", "correct_admission_and_refusal",
    "correct_authority_narrowing", "replay_rejection", "revocation_propagation",
    "no_source_free_privacy_violation", "acceptable_observed_latency",
    "reproducible_evidence_package")

# Commercial criteria — start empty; can never be generated as completed.
_COMMERCIAL_CRITERIA: tuple[str, ...] = (
    "named_vendor_technical_owner", "named_enterprise_technical_owner", "named_decision_maker",
    "signed_scope", "payment_status", "pilot_completion", "renewal_or_purchase_decision",
    "public_reference_permission")


def pilot_map() -> dict[str, object]:
    """The mutual action plan with technical criteria and empty commercial criteria."""
    plan: dict[str, object] = {
        "schema_version": "1.0",
        "stages": list(_MAP_STAGES),
        "technical_success_criteria": {c: "checkable" for c in _TECHNICAL_CRITERIA},
        "commercial_success_criteria": {c: None for c in _COMMERCIAL_CRITERIA},
        "note": (
            "commercial criteria start empty and cannot be generated as completed; they require "
            "explicit observed human evidence"),
        "label": "local_demo",
    }
    assert_commercial_public_asset(plan, source="pilot-map.json")
    return plan


def decision_gates() -> dict[str, object]:
    """The v4.3 pilot decision gates (technical vs. human, honestly separated)."""
    gates: dict[str, object] = {
        "schema_version": "1.0",
        "gates": [
            {"gate": "before full federation", "required": ["one bilateral integration",
                                                            "one paid pilot"]},
            {"gate": "before hosted SaaS", "required": ["three customers ask for hosted operation",
                                                        "customers will pay to fund it"]},
            {"gate": "before a public trust registry",
             "required": ["five active issuers", "five relying parties",
                          "a real governance requirement"]},
        ],
        "commercial_note": (
            "gates that require paid pilots or customers are human milestones, never fabricated"),
        "label": "local_demo",
    }
    assert_commercial_public_asset(gates, source="pilot-gates.json")
    return gates
