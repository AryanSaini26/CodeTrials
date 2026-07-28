"""Plan comparison and approval-invalidating supersession."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.exchange.common import hash_obj, make_id
from codetrials.transactions.plans.schema import TransactionPlan


@dataclass(frozen=True, slots=True)
class PlanComparison:
    status: str
    old_plan_hash: str
    new_plan_hash: str
    changed_fields: tuple[str, ...]
    approval_invalidated: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "4.9",
            "status": self.status,
            "old_plan_hash": self.old_plan_hash,
            "new_plan_hash": self.new_plan_hash,
            "changed_fields": list(self.changed_fields),
            "approval_invalidated": self.approval_invalidated,
        }


def compare_plans(old: TransactionPlan, new: TransactionPlan) -> PlanComparison:
    ignored = {"plan_id", "plan_version", "status", "supersedes_plan_hash"}
    old_data = old.model_dump(mode="json")
    new_data = new.model_dump(mode="json")
    changed = tuple(sorted(
        field
        for field in old_data
        if field not in ignored and old_data[field] != new_data[field]
    ))
    return PlanComparison(
        status="same" if not changed else "changed",
        old_plan_hash=hash_obj(old_data),
        new_plan_hash=hash_obj(new_data),
        changed_fields=changed,
        approval_invalidated=bool(changed),
    )


def supersede_plan(
    plan: TransactionPlan, changes: dict[str, object]
) -> TransactionPlan:
    data = plan.model_dump(mode="json")
    old_hash = hash_obj(data)
    data.update(changes)
    data["plan_version"] = plan.plan_version + 1
    data["status"] = "draft"
    data["supersedes_plan_hash"] = old_hash
    seed = {key: value for key, value in data.items() if key != "plan_id"}
    data["plan_id"] = make_id("transaction-plan", [seed])
    return TransactionPlan.model_validate(data)
