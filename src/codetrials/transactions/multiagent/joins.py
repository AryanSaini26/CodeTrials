"""Deterministic sub-transaction join semantics."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.transactions.multiagent.subtransactions import SubTransactionResult

JoinMode = Literal["all_required", "quorum", "first_valid", "optional", "human_selected"]


class JoinPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    mode: JoinMode
    member_ids: list[str]
    quorum: int = Field(default=1, ge=1)
    selected_ids: list[str] = Field(default_factory=list)


def evaluate_join(
    policy: JoinPolicy, results: dict[str, SubTransactionResult]
) -> tuple[bool, list[str]]:
    passed = [
        member
        for member in policy.member_ids
        if member in results and results[member].status == "passed"
    ]
    if policy.mode == "all_required":
        return len(passed) == len(policy.member_ids), passed
    if policy.mode == "quorum":
        return len(passed) >= policy.quorum, passed
    if policy.mode == "first_valid":
        return bool(passed), passed[:1]
    if policy.mode == "optional":
        unsafe = any(
            item.status in {"unknown", "manual_recovery_required"}
            for item in results.values()
        )
        return not unsafe, passed
    selected = set(policy.selected_ids)
    return bool(selected) and selected <= set(passed), sorted(selected)

