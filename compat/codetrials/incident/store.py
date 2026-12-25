"""Local storage for AI Change Incident Forensics.

The v1.7 incident layer is local-first and fixture-driven. It stores only managed
CodeTrials artifacts under ``.codetrials/incidents``. Public artifacts use
redacted summaries, categories, buckets, and hashes; raw provider payloads should
be referenced by ``raw_private_ref`` in later phases, not copied here.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.attribution import (
    IncidentAttribution,
    attribution_to_json,
    load_attribution_file,
)
from codetrials.incident.causal_graph import (
    IncidentCausalGraph,
    causal_graph_to_json,
    load_causal_graph_file,
)
from codetrials.incident.failure import (
    IncidentFailureClassification,
    failure_classification_to_json,
    load_failure_classification_file,
)
from codetrials.incident.followups import (
    IncidentFollowups,
    followups_to_json,
    load_followups_file,
)
from codetrials.incident.impact import (
    IncidentImpact,
    impact_to_json,
    load_impact_file,
)
from codetrials.incident.linkage import (
    IncidentReleaseLinkResult,
    linkage_result_to_json,
    load_linkage_result_file,
)
from codetrials.incident.model import (
    IncidentSignal,
    incident_signal_to_json,
    validate_incident_signal,
)
from codetrials.incident.observability import (
    IncidentObservabilityCorrelation,
    load_observability_correlation_file,
    observability_correlation_to_json,
)
from codetrials.incident.policy_update import (
    IncidentPolicyUpdatePlan,
    load_policy_update_plan_file,
    policy_update_plan_to_json,
)
from codetrials.incident.postmortem import load_postmortem_file
from codetrials.incident.proof import (
    IncidentProof,
    incident_proof_to_json,
    load_incident_proof_file,
)
from codetrials.incident.recovery import (
    IncidentRecoveryPlan,
    load_recovery_plan_file,
    recovery_plan_to_json,
)
from codetrials.incident.recovery_verification import (
    IncidentRecoveryVerification,
    load_recovery_verification_file,
    recovery_verification_to_json,
)
from codetrials.incident.runbook import (
    IncidentRecoveryExecution,
    IncidentRunbook,
    load_recovery_execution_file,
    recovery_execution_to_json,
)
from codetrials.incident.timeline import (
    IncidentTimeline,
    load_timeline_file,
    timeline_to_json,
)

INCIDENT_LATEST_FILES: tuple[str, ...] = (
    "incident.json",
    "linked-release.json",
    "timeline.json",
    "causal-graph.json",
    "attribution.json",
    "failure-classification.json",
    "impact.json",
    "recovery-plan.json",
    "recovery-verification.json",
    "runbook.md",
    "recovery-execution.json",
    "postmortem.md",
    "followups.json",
    "policy-update-plan.json",
    "incident-proof.json",
    "pr-comment.md",
    "pr-check.json",
    "github-issue.json",
    "observability-correlation.json",
)

INCIDENT_RECORD_DIRS: tuple[str, ...] = (
    "incidents",
    "timelines",
    "causal-graphs",
    "proofs",
    "evidence",
    "demo-fixtures",
)

INCIDENT_LATEST_DIRS: tuple[str, ...] = ("reports",)


@dataclass(frozen=True, slots=True)
class IncidentCleanResult:
    base_dir: Path
    targets: tuple[Path, ...]
    deleted: bool


def incident_base_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "incidents"


def incident_latest_dir(repo_root: Path) -> Path:
    return incident_base_dir(repo_root) / "latest"


def init_layout(repo_root: Path) -> Path:
    base = incident_base_dir(repo_root)
    latest = incident_latest_dir(repo_root)
    latest.mkdir(parents=True, exist_ok=True)
    for directory in INCIDENT_LATEST_DIRS:
        (latest / directory).mkdir(parents=True, exist_ok=True)
    for directory in INCIDENT_RECORD_DIRS:
        (base / directory).mkdir(parents=True, exist_ok=True)
    return base


def is_initialized(repo_root: Path) -> bool:
    base = incident_base_dir(repo_root)
    return base.is_dir() and incident_latest_dir(repo_root).is_dir()


def status_summary(repo_root: Path) -> dict[str, object]:
    base = incident_base_dir(repo_root)
    latest = incident_latest_dir(repo_root)
    summary: dict[str, object] = {
        "initialized": is_initialized(repo_root),
        "base_dir": str(base),
    }
    for name in INCIDENT_LATEST_FILES:
        summary[name] = (latest / name).is_file()
    for name in INCIDENT_RECORD_DIRS:
        directory = base / name
        summary[name] = (
            len([p for p in directory.iterdir() if not p.name.startswith(".")])
            if directory.is_dir()
            else 0
        )
    return summary


def _managed_base(repo_root: Path) -> Path:
    root = repo_root.resolve()
    base = incident_base_dir(root).resolve()
    codetrials_dir = (root / ".codetrials").resolve()
    try:
        base.relative_to(codetrials_dir)
    except ValueError as error:
        raise ValueError(f"refusing to manage path outside .codetrials: {base}") from error
    if base == codetrials_dir:
        raise ValueError("refusing to clean the entire .codetrials directory")
    return base


def clean_layout(repo_root: Path, *, confirm: bool = False) -> IncidentCleanResult:
    base = _managed_base(repo_root)
    if not base.exists():
        return IncidentCleanResult(base_dir=base, targets=(), deleted=False)
    targets = tuple(sorted(base.iterdir()))
    if confirm:
        shutil.rmtree(base)
        return IncidentCleanResult(base_dir=base, targets=targets, deleted=True)
    return IncidentCleanResult(base_dir=base, targets=targets, deleted=False)


def save_incident_signal(repo_root: Path, signal: IncidentSignal) -> Path:
    base = init_layout(repo_root)
    record_path = base / "incidents" / f"{signal.incident_id}.json"
    text = incident_signal_to_json(signal)
    record_path.write_text(text, encoding="utf-8")
    (incident_latest_dir(repo_root) / "incident.json").write_text(text, encoding="utf-8")
    return record_path


def load_incident_signal(repo_root: Path, incident_id: str) -> IncidentSignal:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "incident.json"
    else:
        path = incident_base_dir(repo_root) / "incidents" / f"{incident_id}.json"
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise FileNotFoundError(f"incident signal not found: {incident_id}") from error
    if not isinstance(data, dict):
        raise ValueError(f"incident signal file must contain an object: {path}")
    payload = cast(Mapping[str, object], data)
    return validate_incident_signal(payload)


def save_release_linkage(repo_root: Path, result: IncidentReleaseLinkResult) -> Path:
    init_layout(repo_root)
    text = linkage_result_to_json(result)
    path = incident_latest_dir(repo_root) / "linked-release.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "incidents"
        / f"{result.incident_id}-linked-release.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_release_linkage(repo_root: Path, incident_id: str = "latest") -> IncidentReleaseLinkResult:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "linked-release.json"
    else:
        path = incident_base_dir(repo_root) / "incidents" / f"{incident_id}-linked-release.json"
    return load_linkage_result_file(path)


def save_incident_timeline(repo_root: Path, timeline: IncidentTimeline) -> Path:
    init_layout(repo_root)
    text = timeline_to_json(timeline)
    path = incident_latest_dir(repo_root) / "timeline.json"
    path.write_text(text, encoding="utf-8")
    record_path = incident_base_dir(repo_root) / "timelines" / f"{timeline.incident_id}.json"
    record_path.write_text(text, encoding="utf-8")
    return path


def load_incident_timeline(repo_root: Path, incident_id: str = "latest") -> IncidentTimeline:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "timeline.json"
    else:
        path = incident_base_dir(repo_root) / "timelines" / f"{incident_id}.json"
    return load_timeline_file(path)


def save_causal_graph(repo_root: Path, graph: IncidentCausalGraph) -> Path:
    init_layout(repo_root)
    text = causal_graph_to_json(graph)
    path = incident_latest_dir(repo_root) / "causal-graph.json"
    path.write_text(text, encoding="utf-8")
    record_path = incident_base_dir(repo_root) / "causal-graphs" / f"{graph.incident_id}.json"
    record_path.write_text(text, encoding="utf-8")
    return path


def load_causal_graph(repo_root: Path, incident_id: str = "latest") -> IncidentCausalGraph:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "causal-graph.json"
    else:
        path = incident_base_dir(repo_root) / "causal-graphs" / f"{incident_id}.json"
    return load_causal_graph_file(path)


def save_attribution(repo_root: Path, attribution: IncidentAttribution) -> Path:
    init_layout(repo_root)
    text = attribution_to_json(attribution)
    path = incident_latest_dir(repo_root) / "attribution.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "evidence"
        / f"{attribution.incident_id}-attribution.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_attribution(repo_root: Path, incident_id: str = "latest") -> IncidentAttribution:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "attribution.json"
    else:
        path = incident_base_dir(repo_root) / "evidence" / f"{incident_id}-attribution.json"
    return load_attribution_file(path)


def save_failure_classification(
    repo_root: Path,
    classification: IncidentFailureClassification,
) -> Path:
    init_layout(repo_root)
    text = failure_classification_to_json(classification)
    path = incident_latest_dir(repo_root) / "failure-classification.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "evidence"
        / f"{classification.incident_id}-failure-classification.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_failure_classification(
    repo_root: Path,
    incident_id: str = "latest",
) -> IncidentFailureClassification:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "failure-classification.json"
    else:
        path = (
            incident_base_dir(repo_root)
            / "evidence"
            / f"{incident_id}-failure-classification.json"
        )
    return load_failure_classification_file(path)


def save_impact(repo_root: Path, impact: IncidentImpact) -> Path:
    init_layout(repo_root)
    text = impact_to_json(impact)
    path = incident_latest_dir(repo_root) / "impact.json"
    path.write_text(text, encoding="utf-8")
    record_path = incident_base_dir(repo_root) / "evidence" / f"{impact.incident_id}-impact.json"
    record_path.write_text(text, encoding="utf-8")
    return path


def load_impact(repo_root: Path, incident_id: str = "latest") -> IncidentImpact:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "impact.json"
    else:
        path = incident_base_dir(repo_root) / "evidence" / f"{incident_id}-impact.json"
    return load_impact_file(path)


def save_recovery_plan(repo_root: Path, plan: IncidentRecoveryPlan) -> Path:
    init_layout(repo_root)
    text = recovery_plan_to_json(plan)
    path = incident_latest_dir(repo_root) / "recovery-plan.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "evidence"
        / f"{plan.incident_id}-recovery-plan.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_recovery_plan(repo_root: Path, incident_id: str = "latest") -> IncidentRecoveryPlan:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "recovery-plan.json"
    else:
        path = incident_base_dir(repo_root) / "evidence" / f"{incident_id}-recovery-plan.json"
    return load_recovery_plan_file(path)


def save_recovery_verification(
    repo_root: Path,
    verification: IncidentRecoveryVerification,
) -> Path:
    init_layout(repo_root)
    text = recovery_verification_to_json(verification)
    path = incident_latest_dir(repo_root) / "recovery-verification.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "evidence"
        / f"{verification.incident_id}-recovery-verification.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_recovery_verification(
    repo_root: Path,
    incident_id: str = "latest",
) -> IncidentRecoveryVerification:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "recovery-verification.json"
    else:
        path = (
            incident_base_dir(repo_root)
            / "evidence"
            / f"{incident_id}-recovery-verification.json"
        )
    return load_recovery_verification_file(path)


def save_runbook(repo_root: Path, runbook: IncidentRunbook) -> Path:
    init_layout(repo_root)
    path = incident_latest_dir(repo_root) / "runbook.md"
    path.write_text(runbook.markdown, encoding="utf-8")
    record_path = incident_base_dir(repo_root) / "evidence" / f"{runbook.incident_id}-runbook.md"
    record_path.write_text(runbook.markdown, encoding="utf-8")
    return path


def save_recovery_execution(
    repo_root: Path,
    execution: IncidentRecoveryExecution,
) -> Path:
    init_layout(repo_root)
    text = recovery_execution_to_json(execution)
    path = incident_latest_dir(repo_root) / "recovery-execution.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "evidence"
        / f"{execution.incident_id}-recovery-execution.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_recovery_execution(
    repo_root: Path,
    incident_id: str = "latest",
) -> IncidentRecoveryExecution:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "recovery-execution.json"
    else:
        path = (
            incident_base_dir(repo_root)
            / "evidence"
            / f"{incident_id}-recovery-execution.json"
        )
    return load_recovery_execution_file(path)


def save_postmortem(repo_root: Path, incident_id: str, text: str) -> Path:
    init_layout(repo_root)
    path = incident_latest_dir(repo_root) / "postmortem.md"
    path.write_text(text, encoding="utf-8")
    record_path = incident_base_dir(repo_root) / "evidence" / f"{incident_id}-postmortem.md"
    record_path.write_text(text, encoding="utf-8")
    return path


def load_postmortem(repo_root: Path, incident_id: str = "latest") -> str:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "postmortem.md"
    else:
        path = incident_base_dir(repo_root) / "evidence" / f"{incident_id}-postmortem.md"
    return load_postmortem_file(path)


def save_followups(repo_root: Path, followups: IncidentFollowups) -> Path:
    init_layout(repo_root)
    text = followups_to_json(followups)
    path = incident_latest_dir(repo_root) / "followups.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "evidence"
        / f"{followups.incident_id}-followups.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_followups(repo_root: Path, incident_id: str = "latest") -> IncidentFollowups:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "followups.json"
    else:
        path = incident_base_dir(repo_root) / "evidence" / f"{incident_id}-followups.json"
    return load_followups_file(path)


def save_policy_update_plan(repo_root: Path, plan: IncidentPolicyUpdatePlan) -> Path:
    init_layout(repo_root)
    text = policy_update_plan_to_json(plan)
    path = incident_latest_dir(repo_root) / "policy-update-plan.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "evidence"
        / f"{plan.incident_id}-policy-update-plan.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_policy_update_plan(
    repo_root: Path,
    incident_id: str = "latest",
) -> IncidentPolicyUpdatePlan:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "policy-update-plan.json"
    else:
        path = incident_base_dir(repo_root) / "evidence" / f"{incident_id}-policy-update-plan.json"
    return load_policy_update_plan_file(path)


def save_incident_proof(repo_root: Path, proof: IncidentProof) -> Path:
    init_layout(repo_root)
    text = incident_proof_to_json(proof)
    path = incident_latest_dir(repo_root) / "incident-proof.json"
    path.write_text(text, encoding="utf-8")
    record_path = incident_base_dir(repo_root) / "proofs" / f"{proof.proof_id}.json"
    record_path.write_text(text, encoding="utf-8")
    return path


def load_incident_proof(repo_root: Path, incident_id: str = "latest") -> IncidentProof:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "incident-proof.json"
    else:
        path = incident_base_dir(repo_root) / "proofs" / f"{incident_id}.json"
    return load_incident_proof_file(path)


def save_observability_correlation(
    repo_root: Path,
    correlation: IncidentObservabilityCorrelation,
) -> Path:
    init_layout(repo_root)
    text = observability_correlation_to_json(correlation)
    path = incident_latest_dir(repo_root) / "observability-correlation.json"
    path.write_text(text, encoding="utf-8")
    record_path = (
        incident_base_dir(repo_root)
        / "evidence"
        / f"{correlation.incident_id}-observability-correlation.json"
    )
    record_path.write_text(text, encoding="utf-8")
    return path


def load_observability_correlation(
    repo_root: Path,
    incident_id: str = "latest",
) -> IncidentObservabilityCorrelation:
    init_layout(repo_root)
    if incident_id == "latest":
        path = incident_latest_dir(repo_root) / "observability-correlation.json"
    else:
        path = (
            incident_base_dir(repo_root)
            / "evidence"
            / f"{incident_id}-observability-correlation.json"
        )
    return load_observability_correlation_file(path)
