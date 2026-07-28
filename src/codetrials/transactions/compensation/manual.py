"""Source-free manual recovery packages for residual state."""

from __future__ import annotations

from codetrials.exchange.common import hash_obj, make_id
from codetrials.transactions.compensation.executor import CompensationExecution
from codetrials.transactions.compensation.schema import CompensationPlan


def build_manual_recovery_package(
    plan: CompensationPlan,
    results: dict[str, CompensationExecution],
    *,
    created_at: str,
) -> dict[str, object]:
    unresolved = sorted(
        step_id
        for step_id, result in results.items()
        if result.status != "compensated"
    )
    unresolved.extend(plan.irreversible_step_ids)
    unresolved = sorted(set(unresolved))
    values = {
        "transaction_id": plan.transaction_id,
        "plan_hash": plan.plan_hash,
        "unresolved_step_ids": unresolved,
        "created_at": created_at,
        "required_action": "recovery_operator_review",
    }
    return {
        "schema_version": "4.9",
        "recovery_package_id": make_id("recovery-package", [values]),
        **values,
        "package_hash": hash_obj(values),
        "reason_codes": ["TRANSACTION_MANUAL_RECOVERY_REQUIRED"],
    }
