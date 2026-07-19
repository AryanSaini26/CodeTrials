"""Fixture-first controlled AuditOps execution orchestrator."""

from __future__ import annotations

import sys
from typing import Literal

from codetrials.auditops.execution.results import (
    ExecutionProvenance,
    ExecutionRun,
    NormalizedTestResult,
)
from codetrials.auditops.plans import TechnicalTestPlan
from codetrials.exchange.common import hash_obj

ExecutionMode = Literal["fixture", "sandbox", "customer_controlled", "confirmed_pilot"]


def execute_plan(
    plan: TechnicalTestPlan | dict[str, object],
    *,
    mode: ExecutionMode,
) -> ExecutionRun:
    """Execute an AuditOps plan in a controlled mode.

    Fixture mode is deterministic and does not run external commands. Non-fixture modes are gated
    by explicit plan approval and currently return environment_invalid until a customer-controlled
    runner is configured.
    """

    current = (
        plan
        if isinstance(plan, TechnicalTestPlan)
        else TechnicalTestPlan.model_validate(plan)
    )
    if mode != "fixture" and current.approval_status != "approved":
        raise ValueError("non-fixture AuditOps execution requires approved plan")
    provenance = ExecutionProvenance(
        environment_category=mode,
        runtime_version=f"python-{sys.version_info.major}.{sys.version_info.minor}",
        configuration_hash=hash_obj(
            {
                "mode": mode,
                "plan_hash": current.plan_hash,
                "test_ids": current.test_ids,
            }
        ),
        scope_hash=current.scope_hash,
        network_enabled=False,
        resource_limits=["no_network", "fixture_only", "no_host_credentials"],
        cleanup_status="completed",
        limitations=[
            "fixture mode performs deterministic result normalization only",
            "external execution requires explicit configuration and confirmation",
        ],
    )
    results = [_result_for(test_id, current, mode) for test_id in current.test_ids]
    statuses = {result.status for result in results}
    status = "environment_invalid" if "environment_invalid" in statuses else (
        "failed" if "failed" in statuses else "passed"
    )
    result_hash = hash_obj([_stable(result.to_public_dict()) for result in results])
    proof_body = {
        "plan_hash": current.plan_hash,
        "provenance": _stable(provenance.to_public_dict()),
        "result_hash": result_hash,
        "mode": mode,
    }
    run = ExecutionRun(
        run_id=f"run-{hash_obj(proof_body)[:12]}",
        plan_id=current.plan_id,
        plan_hash=current.plan_hash,
        mode=mode,
        status=status,
        provenance=provenance,
        results=results,
        result_hash=result_hash,
        integrity_proof_hash=hash_obj(proof_body),
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    run.to_public_dict()
    return run


def _result_for(
    test_id: str,
    plan: TechnicalTestPlan,
    mode: ExecutionMode,
) -> NormalizedTestResult:
    control_id = next(
        (item.control_id for item in plan.tests if item.test_id == test_id),
        f"ctl-{test_id.removeprefix('test-')}",
    )
    status = "passed" if mode == "fixture" else "environment_invalid"
    evidence_hash = hash_obj(
        {
            "plan_hash": plan.plan_hash,
            "test_id": test_id,
            "mode": mode,
            "status": status,
        }
    )
    return NormalizedTestResult(
        test_id=test_id,
        control_id=control_id,
        status=status,
        duration_ms=0,
        evidence_hash=evidence_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        if status == "passed"
        else ["AUDITOPS_ENVIRONMENT_INVALID"],
    )


def _stable(payload: dict[str, object]) -> dict[str, object]:
    stable = dict(payload)
    stable.pop("generated_at", None)
    return stable
