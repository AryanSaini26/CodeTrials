"""Reviewed-template drafts for common operational invariants."""

from __future__ import annotations

from codetrials.twin.ir.expressions import Expression
from codetrials.twin.properties.schema import (
    Assumption,
    PropertyBundle,
    PropertyCategory,
    PropertySpecification,
)


def _property(
    name: str,
    category: PropertyCategory,
    left: str,
    right: str | bool | int,
    *,
    applies_to: str = "state",
    bound: int | None = None,
    assumptions: tuple[str, ...] = (),
) -> PropertySpecification:
    return PropertySpecification.model_validate({
        "property_id": f"property-{name}",
        "category": category,
        "applies_to": applies_to,
        "predicate": Expression(operator="eq", operands=(f"${left}", right)),
        "bound": bound,
        "assumption_ids": assumptions,
        "limitations": ("template_requires_model_variable_binding_review",),
    })


SAFETY_TEMPLATES: tuple[PropertySpecification, ...] = (
    _property(
        "no-authority-expansion",
        PropertyCategory.AUTHORIZATION,
        "authority_conserved",
        True,
    ),
    _property("no-duplicate-effect", PropertyCategory.IDEMPOTENCY, "duplicate_effect", False),
    _property(
        "irreversible-action-approved",
        PropertyCategory.HUMAN_APPROVAL,
        "irreversible_action_approved",
        True,
    ),
    _property(
        "deployment-requires-passed-ci",
        PropertyCategory.ORDERING,
        "deployment_ci_fresh",
        True,
        applies_to="transition",
    ),
    _property(
        "fencing-token-current",
        PropertyCategory.RESOURCE_CONSISTENCY,
        "fencing_token_current",
        True,
    ),
    _property("no-orphan-credential", PropertyCategory.SAFETY, "orphan_credential", False),
    _property(
        "no-prohibited-data-flow",
        PropertyCategory.DATA_FLOW,
        "prohibited_data_flow",
        False,
        applies_to="information_flow",
    ),
    _property("active-resource-owned", PropertyCategory.INTEGRITY, "active_resource_owned", True),
    _property(
        "segregation-of-duties",
        PropertyCategory.SEGREGATION_OF_DUTIES,
        "duties_segregated",
        True,
    ),
    _property(
        "multi-agent-authority-conserved",
        PropertyCategory.AUTHORIZATION,
        "delegated_authority_conserved",
        True,
        applies_to="path",
    ),
)

LIVENESS_TEMPLATES: tuple[PropertySpecification, ...] = (
    _property(
        "uncertain-eventually-reconciles",
        PropertyCategory.BOUNDED_LIVENESS,
        "uncertain_resolved",
        True,
        applies_to="path",
        bound=10,
        assumptions=("assumption-fair-scheduling",),
    ),
    _property(
        "reservation-eventually-terminal",
        PropertyCategory.BOUNDED_LIVENESS,
        "reservation_terminal",
        True,
        applies_to="path",
        bound=10,
        assumptions=("assumption-fair-scheduling",),
    ),
    _property(
        "compensation-eventually-terminal",
        PropertyCategory.BOUNDED_LIVENESS,
        "compensation_terminal",
        True,
        applies_to="path",
        bound=15,
        assumptions=("assumption-fair-scheduling",),
    ),
    _property(
        "approval-eventually-resolves",
        PropertyCategory.TEMPORAL_DEADLINE,
        "approval_terminal",
        True,
        applies_to="path",
        bound=8,
        assumptions=("assumption-fair-scheduling",),
    ),
)


def install_profile(profile: str) -> PropertyBundle:
    if profile != "safe-software-release":
        raise ValueError(f"unknown property profile: {profile}")
    assumptions = (
        Assumption(
            assumption_id="assumption-fair-scheduling",
            category="fair_scheduling",
            bound=20,
            value_category="bounded_weak_fairness",
        ),
        Assumption(
            assumption_id="assumption-retry-bound",
            category="retry_bound",
            bound=3,
            value_category="finite_retry",
        ),
        Assumption(
            assumption_id="assumption-finite-agents",
            category="finite_agent_set",
            bound=2,
            value_category="two_release_agents",
        ),
        Assumption(
            assumption_id="assumption-bounded-resources",
            category="bounded_resources",
            bound=3,
            value_category="release_fixture_resources",
        ),
    )
    return PropertyBundle(
        profile=profile,
        properties=SAFETY_TEMPLATES + LIVENESS_TEMPLATES,
        assumptions=assumptions,
    )
