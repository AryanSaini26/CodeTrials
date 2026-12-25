"""Commercial validation metrics scaffold and decision gates.

Tracks only the metrics that prove a business — sales, product, and network — and the decision gates
that decide when to build more. The scaffold ships with **no values**: it is a structure to record
against, never a source of invented traction. Recording a metric requires a real, caller-supplied
number; nothing here fabricates progress.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset

SALES_METRICS: tuple[str, ...] = (
    "qualified_buyer_conversations",
    "technical_evaluations",
    "pilot_proposals",
    "paid_pilots",
    "pilot_to_annual_conversions",
    "annual_contract_value_hypothesis",
    "sales_cycle_length_days",
    "expansion_rate",
    "renewal_intent",
)

PRODUCT_METRICS: tuple[str, ...] = (
    "time_to_install",
    "time_to_first_passport",
    "time_to_first_admission_decision",
    "percent_evidence_verified",
    "policy_decision_consistency",
    "stale_evidence_events",
    "approval_required_actions",
    "prevented_bypasses",
    "proof_verification_success",
)

NETWORK_METRICS: tuple[str, ...] = (
    "active_issuers",
    "active_relying_parties",
    "cross_organization_verifications",
    "trusted_relationships",
    "passport_renewals",
    "partner_sourced_opportunities",
)

# Vanity metrics to explicitly not optimize for.
DO_NOT_OPTIMIZE: tuple[str, ...] = (
    "github_stars_alone",
    "number_of_modules",
    "number_of_commands",
    "number_of_documentation_pages",
    "number_of_benchmark_scenarios",
    "changelog_length",
)

# Decision gates: what must be true before building the next thing.
DECISION_GATES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Gate 1 — before finishing v4.2 expansion", (
        "One agent vendor agrees the passport solves a real problem",
        "One enterprise agrees the admission policy is valuable")),
    ("Gate 2 — before full federation", (
        "One bilateral integration",
        "One paid pilot")),
    ("Gate 3 — before hosted SaaS", (
        "Three customers ask for hosted operation",
        "Customers will pay enough to fund reliability and security work")),
    ("Gate 4 — before a public trust registry", (
        "At least five active issuers",
        "At least five relying parties",
        "A real governance requirement")),
    ("Gate 5 — before hiring significantly", (
        "A repeatable paid-pilot motion",
        "At least two annual conversions",
        "A clear buyer and budget owner")),
)

# The twelve execution trials — human work this package prepares for.
EXECUTION_TRIALS: tuple[str, ...] = (
    "Create the three-minute Trust Exchange demo",
    "Create one sample Assurance Passport",
    "Create one sample signed admission receipt",
    "Create the four-week pilot scope",
    "Create a one-page buyer explanation",
    "Create a one-page agent-vendor explanation",
    "Create a target-list template for agent vendors (populate by hand)",
    "Create a target-list template for enterprise buyers (populate by hand)",
    "Run ten vendor calls",
    "Run ten buyer calls",
    "Secure one bilateral design-partner pairing",
    "Close the first paid Trust Exchange pilot",
)

# Trials this package can generate as artifacts vs. human-only field work.
_GENERATED_TRIALS = frozenset(range(0, 8))  # trials 1-8 (0-indexed) produce artifacts


def metrics_scaffold() -> dict[str, object]:
    """Return an empty metrics scaffold; every value is unset until a real number is recorded."""
    scaffold: dict[str, object] = {
        "schema_version": "1.0",
        "sales": {name: None for name in SALES_METRICS},
        "product": {name: None for name in PRODUCT_METRICS},
        "network": {name: None for name in NETWORK_METRICS},
        "do_not_optimize": list(DO_NOT_OPTIMIZE),
        "note": (
            "Ships empty on purpose. Record only real, measured numbers; unset values are honest "
            "about the absence of traction."
        ),
        "label": "local_demo",
        "privacy": "source-free metrics scaffold; no fabricated traction or revenue",
    }
    assert_commercial_public_asset(scaffold, source="metrics-scaffold.json")
    return scaffold


def record_metrics(values: Mapping[str, object]) -> dict[str, object]:
    """Fold caller-supplied real measurements into the scaffold; unknown keys are ignored."""
    scaffold = metrics_scaffold()
    for group in ("sales", "product", "network"):
        bucket = scaffold[group]
        if isinstance(bucket, dict):
            typed_bucket: dict[str, object] = cast("dict[str, object]", bucket)
            for key in list(typed_bucket):
                if key in values:
                    typed_bucket[key] = values[key]
    assert_commercial_public_asset(scaffold, source="metrics-recorded.json")
    return scaffold


def decision_gates() -> dict[str, object]:
    """Return the decision gates and the twelve execution trials (source-free)."""
    gates: dict[str, object] = {
        "schema_version": "1.0",
        "gates": [
            {"gate": name, "required": list(conditions)} for name, conditions in DECISION_GATES],
        "execution_trials": [
            {"index": i + 1, "trial": trial,
             "kind": "generated_artifact" if i in _GENERATED_TRIALS else "field_work"}
            for i, trial in enumerate(EXECUTION_TRIALS)
        ],
        "label": "local_demo",
        "privacy": "source-free decision gates; no fabricated milestones",
    }
    assert_commercial_public_asset(gates, source="decision-gates.json")
    return gates
