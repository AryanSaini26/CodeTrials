"""Bounded branch validation for frozen transaction plans."""

from __future__ import annotations

from codetrials.transactions.plans.schema import PlanBranch


def validate_branch_selection(branch: PlanBranch, selected_step_ids: list[str]) -> bool:
    return (
        0 < len(selected_step_ids) <= branch.max_selections
        and set(selected_step_ids).issubset(set(branch.allowed_step_ids))
    )
