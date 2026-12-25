"""Continuous Agent Assurance Pilot offer, MAP, and metrics (v4.4, Trials 061-065).

Generates the narrow, honest go-to-market artifacts for a single continuous-assurance pilot: one
agent vendor, one enterprise relying party, one passport, one event stream, one protected workflow.
Reuses the commercial honesty guard (no fabricated customers, logos, testimonials, or achieved
revenue; every money figure is a labelled hypothesis) and the v4.3 scope guard. Commercial evidence
fields start empty and can never be generated as completed — human legal review is required and only
observed human evidence turns them true.
"""

from __future__ import annotations

from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.exchange.scope import assert_in_scope

PILOT_NAME = "CodeTrials Continuous Agent Assurance Pilot"

# Commercial evidence fields — start empty; never generated as completed (Ticket 063).
_COMMERCIAL_FIELDS: tuple[str, ...] = (
    "vendor_identified", "enterprise_identified", "named_technical_owners", "named_decision_maker",
    "signed_scope", "price", "invoice_status", "payment_status", "pilot_start", "pilot_completion",
    "renewal_decision", "publishable_reference_permission")

# Honest pilot metrics (Ticket 064) — empty until observed.
_METRICS: tuple[str, ...] = (
    "vendor_integration_time", "enterprise_integration_time", "event_delivery_success",
    "event_verification_success", "decision_latency", "revocation_propagation",
    "false_positive_review_count", "manual_approval_count", "support_hours", "recovery_success",
    "purchase_decision")

_MAP_STAGES: tuple[str, ...] = (
    "discovery", "technical_scoping", "security_review", "transmitter_setup", "receiver_setup",
    "initial_admission", "evidence_degradation", "permit_revocation", "recovery",
    "monitoring_period", "executive_review", "annual_decision")


def pilot_offer() -> dict[str, object]:
    """The narrow continuous-assurance pilot offer (one vendor, one enterprise, one workflow)."""
    offer: dict[str, object] = {
        "schema_version": "1.0",
        "name": PILOT_NAME,
        "vendor_explainer": (
            "You emit one signed trust-status event when your agent's security posture changes; "
            "your enterprise customers automatically re-evaluate access — with no shared secret."
        ),
        "enterprise_explainer": (
            "When an admitted agent's evidence, authority, or posture changes, you verify a signed "
            "event and your own local policy attenuates or revokes access, with a signed response "
            "receipt you can audit offline."
        ),
        "scope": [
            "one agent vendor", "one enterprise relying party", "one Assurance Passport",
            "one event stream", "one MCP or GitHub protected workflow",
            "six required posture-change scenarios", "a fourteen-day monitoring period"],
        "deliverables": ["technical and executive report", "annual renewal proposal"],
        "timeline_hypothesis": "Timeline hypothesis: a fourteen-day monitoring period (planning).",
        "pricing_hypothesis": "Pricing hypothesis: a range, not a quote — a price is a hypothesis "
                              "until a real buyer pays.",
        "exclusions": [
            "not an identity provider, event bus, SIEM, gateway, CA, or registry",
            "no security guarantee, compliance certification, or universal agent score"],
        "requires_human_legal_review": True,
        "label": "local_demo",
    }
    assert_in_scope(offer["enterprise_explainer"], source="signal-pilot-offer.json")
    assert_commercial_public_asset(offer, source="signal-pilot-offer.json")
    return offer


def pilot_map() -> dict[str, object]:
    """The mutual action plan with empty commercial evidence fields."""
    plan: dict[str, object] = {
        "schema_version": "1.0",
        "stages": list(_MAP_STAGES),
        "commercial_evidence": {f: None for f in _COMMERCIAL_FIELDS},
        "note": (
            "commercial evidence starts empty and cannot be generated as completed; it requires "
            "explicit observed human evidence and human legal review"),
        "label": "local_demo",
    }
    assert_commercial_public_asset(plan, source="signal-pilot-map.json")
    return plan


def pilot_metrics_scaffold() -> dict[str, object]:
    """An empty honest pilot-metrics scaffold (no fabricated traction)."""
    scaffold: dict[str, object] = {
        "schema_version": "1.0",
        "metrics": {m: None for m in _METRICS},
        "note": "empty until observed; no ROI/savings without observed inputs; no identities",
        "label": "local_demo",
    }
    assert_commercial_public_asset(scaffold, source="signal-pilot-metrics.json")
    return scaffold
