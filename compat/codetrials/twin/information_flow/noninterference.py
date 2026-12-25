"""Bounded low-observation noninterference checks."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class BoundedExecution(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    execution_id: str
    low_input_hash: str
    high_input_category: str
    low_observation_hash: str
    representable: bool = True


class NoninterferenceResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    execution_pairs_checked: int = Field(ge=0)
    counterexample_pairs: tuple[tuple[str, str], ...]
    proof_claim: str
    limitations: tuple[str, ...]


def check_bounded_noninterference(
    executions: tuple[BoundedExecution, ...],
) -> NoninterferenceResult:
    if not executions or not all(item.representable for item in executions):
        return NoninterferenceResult(
            status="inconclusive",
            execution_pairs_checked=0,
            counterexample_pairs=(),
            proof_claim="none",
            limitations=(
                "noninterference is not representable for all supplied executions",
                "covert and unmodeled flows remain outside the claim",
            ),
        )
    pairs = 0
    counterexamples: list[tuple[str, str]] = []
    for index, left in enumerate(executions):
        for right in executions[index + 1 :]:
            if (
                left.low_input_hash == right.low_input_hash
                and left.high_input_category != right.high_input_category
            ):
                pairs += 1
                if left.low_observation_hash != right.low_observation_hash:
                    counterexamples.append((left.execution_id, right.execution_id))
    return NoninterferenceResult(
        status="counterexample_found" if counterexamples else "bounded_check_passed",
        execution_pairs_checked=pairs,
        counterexample_pairs=tuple(counterexamples),
        proof_claim="bounded_over_declared_execution_set",
        limitations=(
            "claim covers only enumerated finite executions and declared low observations",
            "covert and unmodeled flows are not proved absent",
        ),
    )
