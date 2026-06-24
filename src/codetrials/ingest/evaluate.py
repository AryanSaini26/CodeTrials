"""Diff-level evaluation of ingested agent work (PRs, local diffs)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from codetrials.ingest.models import AgentWorkItem
from codetrials.ingest.store import IngestStore
from codetrials.pr.gate import PRGateReport, analyze_pr


@dataclass(frozen=True, slots=True)
class WorkEvaluation:
    work_item_id: str
    agent_name: str
    agent_vendor: str | None
    source_type: str
    verdict: str
    changed_files: int
    recommended_packs: tuple[str, ...]
    finding_count: int
    injection_signals: int
    reasons: tuple[str, ...]


def evaluate_work_item(
    store: IngestStore, work_item: AgentWorkItem
) -> WorkEvaluation:
    """Run the diff-level gate (security + injection + routing) on a work item."""
    diff_path = store.work_dir(work_item.id) / "diff.patch"
    if not diff_path.is_file():
        raise ValueError(f"work item {work_item.id} has no diff to evaluate")
    diff_text = diff_path.read_text(encoding="utf-8", errors="replace")
    report = analyze_pr(diff_text)
    evaluation = WorkEvaluation(
        work_item_id=work_item.id,
        agent_name=work_item.agent_name,
        agent_vendor=work_item.agent_vendor,
        source_type=work_item.source_type,
        verdict=report.verdict,
        changed_files=len(report.changed_files),
        recommended_packs=report.route.recommended_packs,
        finding_count=len(report.findings),
        injection_signals=len(report.injection_hits),
        reasons=report.reasons,
    )
    _write_evaluation(store, work_item, evaluation, report)
    return evaluation


def _write_evaluation(
    store: IngestStore,
    work_item: AgentWorkItem,
    evaluation: WorkEvaluation,
    report: PRGateReport,
) -> None:
    payload = {
        "evaluation": asdict(evaluation),
        "findings": [
            {"severity": f.severity, "category": f.category, "file": f.file}
            for f in report.findings
        ],
        "claim": "agent reported work complete",
        "independent_result": report.verdict,
    }
    path = store.work_dir(work_item.id) / "evaluation.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
