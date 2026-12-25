"""Bounded multi-agent plan composition, interleavings, authority, and conflicts."""

from codetrials.twin.multiagent.authority import (
    AuthorityConservationResult,
    DelegatedAuthority,
    check_authority_conservation,
    detect_circular_delegation,
)
from codetrials.twin.multiagent.composition import (
    ComposedPlanSet,
    PlanStepReference,
    compose_transaction_plans,
)
from codetrials.twin.multiagent.conflicts import (
    SharedResourceConflict,
    verify_shared_resource_conflicts,
)
from codetrials.twin.multiagent.interleavings import (
    InterleavingResult,
    explore_interleavings,
)

__all__ = [
    "AuthorityConservationResult",
    "ComposedPlanSet",
    "DelegatedAuthority",
    "InterleavingResult",
    "PlanStepReference",
    "SharedResourceConflict",
    "check_authority_conservation",
    "compose_transaction_plans",
    "detect_circular_delegation",
    "explore_interleavings",
    "verify_shared_resource_conflicts",
]
