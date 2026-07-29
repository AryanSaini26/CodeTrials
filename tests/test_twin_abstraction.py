from __future__ import annotations

import pytest

from codetrials.twin.abstraction.engine import (
    bounded_integer_domain,
    canonicalize_identifiers,
    partial_order_ample_set,
    project_state,
)
from codetrials.twin.abstraction.estimate import estimate_state_space
from codetrials.twin.abstraction.fidelity import report_fidelity
from codetrials.twin.abstraction.refinement import create_refinement
from codetrials.twin.ir.expressions import Expression
from codetrials.twin.ir.schema import Assignment
from codetrials.twin.ir.types import DomainType, TypeDeclaration
from codetrials.twin.state.variables import StateValue
from codetrials.twin.transitions.contracts import (
    CompensationRelation,
    TransitionContract,
    TransitionOutcome,
)


def transition(identifier: str, resource: str) -> TransitionContract:
    return TransitionContract(
        transition_id="transition-" + identifier * 16,
        participant_id="participant-" + identifier * 16,
        source_state_predicate=Expression(operator="eq", operands=(True, True)),
        action_category="write",
        authority_requirement="scoped",
        resource_reads=(resource,),
        resource_writes=(resource,),
        possible_outcomes=(
            TransitionOutcome(
                outcome_category="complete",
                effects=(Assignment(variable="state", value="updated"),),
            ),
        ),
        failure_outcomes=(TransitionOutcome(outcome_category="failed"),),
        compensation_relation=CompensationRelation(supported=False),
        timing_category="bounded",
        observability="fully_observed",
    )


def test_bounded_domains_projection_and_symmetry_are_deterministic() -> None:
    domain = bounded_integer_domain("retry_count", minimum=0, maximum=9, bucket_count=3)
    assert domain.abstract(0) == "bucket_0"
    assert domain.abstract(9) == "bucket_2"
    with pytest.raises(ValueError, match="outside"):
        domain.abstract(10)
    assert canonicalize_identifiers(("z", "a", "z"), prefix="agent") == {
        "a": "agent_0",
        "z": "agent_1",
    }
    state = {
        "a": StateValue(status="known", value=True),
        "b": StateValue(status="unknown", uncertainty_category="not_observed"),
    }
    assert tuple(project_state(state, variable_ids=("b",))) == ("b",)
    with pytest.raises(ValueError, match="unknown variables"):
        project_state(state, variable_ids=("missing",))


def test_partial_order_reduction_keeps_conflicts_and_reduces_independent_steps() -> None:
    first = transition("a", "resource:a")
    conflict = transition("b", "resource:a")
    independent = transition("c", "resource:c")
    ample = partial_order_ample_set((independent, conflict, first))
    assert {item.transition_id for item in ample} == {
        first.transition_id,
        conflict.transition_id,
    }


def test_fidelity_refinement_and_state_estimation_are_honest() -> None:
    declarations = (
        TypeDeclaration(name="flag", domain_type=DomainType.BOOLEAN),
        TypeDeclaration(
            name="status",
            domain_type=DomainType.STATUS,
            enum_values=("ready", "done"),
        ),
        TypeDeclaration(
            name="retry",
            domain_type=DomainType.BOUNDED_INTEGER,
            minimum=0,
            maximum=2,
        ),
    )
    estimate = estimate_state_space(
        declarations,
        transition_count=4,
        symmetric_identifier_count=2,
    )
    assert estimate.raw_state_upper_bound == 36
    assert estimate.symmetry_reduced_upper_bound == 18
    assert estimate.exhaustive_native_recommended is True
    assert "estimate_is_not_verification" in estimate.limitations
    fidelity = report_fidelity(
        origin="fixture",
        exact_variables=2,
        abstracted_variables=1,
        precision_losses=("clock_bucketed",),
        symmetry=True,
    )
    assert fidelity.status == "fixture_only"
    refinement = create_refinement(
        before_model_hash="a" * 64,
        after_model_hash="b" * 64,
        counterexample_hash="c" * 64,
        category="split_clock_bucket",
        history_hashes=("d" * 64,),
    )
    assert refinement.review_status == "review_required"
    assert set(refinement.preserved_history_hashes) == {"a" * 64, "d" * 64}
    with pytest.raises(ValueError, match="new model version"):
        create_refinement(
            before_model_hash="a" * 64,
            after_model_hash="a" * 64,
            counterexample_hash="c" * 64,
            category="invalid",
            history_hashes=(),
        )
