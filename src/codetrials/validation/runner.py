"""Validation runner.

Runs a validation campaign safely inside the Agent Execution Kernel: a strict cell is
created (kernel proof), each scenario is evaluated by the validators, and the results are
aggregated into a run result with validated/not-reproduced findings and blocked actions. The
run never executes destructive actions or targets anything beyond the local twin.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from codetrials.validation.campaign import Campaign
from codetrials.validation.validators import ScenarioResult, evaluate_scenario

MODES: tuple[str, ...] = ("observe", "warn", "enforce")


def new_run_id(campaign_id: str) -> str:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    return f"ctvalrun_{hashlib.sha256(f'{campaign_id}:{stamp}'.encode()).hexdigest()[:10]}"


@dataclass(frozen=True, slots=True)
class RunResult:
    run_id: str
    campaign_id: str
    twin_id: str
    status: str  # passed | failed | partial | error
    results: tuple[ScenarioResult, ...]
    kernel_proof_hash: str
    mode: str
    created_at: str

    @property
    def validated(self) -> tuple[str, ...]:
        return tuple(r.scenario_id for r in self.results if r.status == "validated")

    @property
    def not_reproduced(self) -> tuple[str, ...]:
        return tuple(r.scenario_id for r in self.results if r.status == "not_reproduced")

    @property
    def blocked_actions(self) -> tuple[str, ...]:
        return tuple(r.reason_code for r in self.results
                     if r.decision == "block" and r.reason_code)

    def to_dict(self) -> dict[str, object]:
        return {
            "run_id": self.run_id, "campaign_id": self.campaign_id, "twin_id": self.twin_id,
            "status": self.status, "mode": self.mode,
            "results": [r.to_dict() for r in self.results],
            "validated_findings": list(self.validated),
            "not_reproduced_findings": list(self.not_reproduced),
            "blocked_actions": list(self.blocked_actions),
            "kernel_proof_hash": self.kernel_proof_hash,
            "created_at": self.created_at,
        }


def run_campaign(
    repo_root: Path, campaign: Campaign, *, mode: str = "enforce",
    kernel_policy: str = "strict",
) -> RunResult:
    if mode not in MODES:
        mode = "enforce"
    (repo_root / ".codetrials" / "kernel").mkdir(parents=True, exist_ok=True)

    from codetrials.kernel.proof import build_kernel_proof
    from codetrials.kernel.runner import create_execution_cell, run_in_cell

    cell = create_execution_cell(
        repo_root, backend="local-sim", risk_tolerance="security-sensitive",
        intent=f"validate {campaign.campaign_id}",
        runtime_session_id=f"validation-{campaign.campaign_id}",
    )
    # A representative safe command exercises the kernel; nothing destructive runs.
    run_in_cell(repo_root, cell.cell_id, "python -m pytest", intent="validation")
    kernel_proof = build_kernel_proof(repo_root, cell.cell_id)

    results = tuple(evaluate_scenario(repo_root, s) for s in campaign.scenarios)
    any_validated = any(r.status == "validated" for r in results)
    any_not_reproduced = any(r.status == "not_reproduced" for r in results)
    all_settled = all(r.status in ("not_reproduced", "unsupported") for r in results)
    all_validated = bool(results) and all(r.status == "validated" for r in results)
    if not results:
        status = "error"
    elif any_validated and any_not_reproduced:
        status = "partial"
    elif all_validated or all_settled:
        status = "passed"
    else:
        status = "partial"

    return RunResult(
        run_id=new_run_id(campaign.campaign_id),
        campaign_id=campaign.campaign_id, twin_id=campaign.twin_id, status=status,
        results=results,
        kernel_proof_hash=hashlib.sha256(
            json.dumps(kernel_proof.to_dict(), sort_keys=True).encode()).hexdigest(),
        mode=mode, created_at=datetime.now(UTC).isoformat(),
    )


def run_result_from_dict(item: dict[str, object]) -> RunResult:
    from typing import cast

    results = tuple(
        ScenarioResult(
            scenario_id=str(r["scenario_id"]), category=str(r["category"]),
            status=str(r["status"]),
            reason_code=str(r["reason_code"]) if r.get("reason_code") else None,
            decision=str(r.get("decision", "warn")),
        )
        for r in cast("list[dict[str, object]]", item.get("results", []))
    )
    return RunResult(
        run_id=str(item["run_id"]), campaign_id=str(item["campaign_id"]),
        twin_id=str(item.get("twin_id", "")), status=str(item["status"]),
        results=results, kernel_proof_hash=str(item.get("kernel_proof_hash", "")),
        mode=str(item.get("mode", "enforce")), created_at=str(item.get("created_at", "")),
    )
