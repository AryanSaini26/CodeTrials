"""Shared-resource conflict verification across plans."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.multiagent.composition import ComposedPlanSet


class SharedResourceConflict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    resource_hash: str
    left_step_ref: str
    right_step_ref: str
    severity: str
    requires_serialization: bool


def verify_shared_resource_conflicts(
    composition: ComposedPlanSet,
) -> tuple[SharedResourceConflict, ...]:
    conflicts: list[SharedResourceConflict] = []
    for index, left in enumerate(composition.steps):
        for right in composition.steps[index + 1 :]:
            if (
                left.plan_hash == right.plan_hash
                or left.resource_hash != right.resource_hash
            ):
                continue
            if left.effect_class == "read_only" and right.effect_class == "read_only":
                continue
            conflicts.append(
                SharedResourceConflict(
                    resource_hash=left.resource_hash,
                    left_step_ref=f"{left.plan_hash}:{left.step_id}",
                    right_step_ref=f"{right.plan_hash}:{right.step_id}",
                    severity=(
                        "critical"
                        if "irreversible" in {left.effect_class, right.effect_class}
                        else "high"
                    ),
                    requires_serialization=True,
                )
            )
    return tuple(
        sorted(conflicts, key=lambda item: (item.resource_hash, item.left_step_ref))
    )
