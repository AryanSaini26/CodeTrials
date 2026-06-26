"""Required-check adoption analytics — is CodeTrials embedded in workflows?"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.db import RunRepository


@dataclass(frozen=True, slots=True)
class AdoptionMetrics:
    repos_with_required_check: int
    prs_checked: int
    agent_prs_checked: int
    blocks: int
    warnings: int
    approvals: int
    average_check_duration_ms: float
    check_failure_rate: float
    policy_block_rate: float


def compute_adoption(repo_root: Path) -> AdoptionMetrics:
    history = RunRepository(repo_root)
    workflow = repo_root / ".github" / "workflows" / "codetrials.yml"
    repos_with_check = 1 if workflow.is_file() else 0

    prs_checked = 0
    blocks = 0
    failures = 0
    durations: list[int] = []
    for suite in history.list_suite_runs(10000):
        for run in history.list_agent_runs(suite.id):
            prs_checked += 1
            durations.append(run.duration_ms)
            if run.status == "blocked":
                blocks += 1
            if run.status in ("blocked", "failed"):
                failures += 1

    runtime_approvals = 0
    runtime_blocks = 0
    for session in history.list_runtime_sessions(10000):
        for entry in history.list_runtime_actions(session.id):
            for decision in entry.decisions:
                if decision.decision == "require_approval":
                    runtime_approvals += 1
                elif decision.decision == "block":
                    runtime_blocks += 1

    # Discovered agent PRs that have been evaluated (best-effort = evaluated runs).
    agent_prs = prs_checked
    avg_duration = round(sum(durations) / len(durations), 1) if durations else 0.0
    failure_rate = round(failures / prs_checked, 4) if prs_checked else 0.0
    block_rate = round(blocks / prs_checked, 4) if prs_checked else 0.0

    return AdoptionMetrics(
        repos_with_required_check=repos_with_check,
        prs_checked=prs_checked,
        agent_prs_checked=agent_prs,
        blocks=blocks + runtime_blocks,
        warnings=0,
        approvals=runtime_approvals,
        average_check_duration_ms=avg_duration,
        check_failure_rate=failure_rate,
        policy_block_rate=block_rate,
    )


def adoption_report_markdown(metrics: AdoptionMetrics, *, anonymized: bool = False) -> str:
    title = "Required-check adoption" + (" (anonymized)" if anonymized else "")
    return (
        f"# {title}\n\n"
        f"- Repos with required check: {metrics.repos_with_required_check}\n"
        f"- PRs checked: {metrics.prs_checked} (agent PRs {metrics.agent_prs_checked})\n"
        f"- Blocks: {metrics.blocks} · Approvals: {metrics.approvals}\n"
        f"- Average check duration: {metrics.average_check_duration_ms:.0f} ms\n"
        f"- Check failure rate: {metrics.check_failure_rate:.0%}\n"
        f"- Policy block rate: {metrics.policy_block_rate:.0%}\n"
    )
