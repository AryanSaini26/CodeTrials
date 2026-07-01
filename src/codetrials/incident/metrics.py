"""Local incident metrics.

Metrics are computed from managed incident-forensics artifacts only. Empty stores
are clearly labeled demo mode, and rate-style buckets are estimates rather than
production, customer, or revenue measurements.
"""

from __future__ import annotations

import html
import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from codetrials.incident.attribution import IncidentAttribution, load_attribution_file
from codetrials.incident.failure import (
    IncidentFailureClassification,
    load_failure_classification_file,
)
from codetrials.incident.followups import load_followups_file
from codetrials.incident.model import IncidentSignal, load_incident_signal_file
from codetrials.incident.recovery_verification import load_recovery_verification_file


@dataclass(frozen=True, slots=True)
class IncidentMetrics:
    incidents_ingested: int
    incidents_linked_to_ai_changes: int
    incidents_ai_change_likely: int
    incidents_ai_change_unlikely: int
    incidents_insufficient_evidence: int
    failure_modes_by_bucket: dict[str, int]
    recovery_plans_generated: int
    recovery_verified: int
    postmortems_generated: int
    followups_generated: int
    policy_updates_generated: int
    mean_time_to_detection_bucket: str
    mean_time_to_recovery_bucket: str
    change_failure_rate_ai_bucket: str
    rework_rate_ai_bucket: str
    recurrence_prevention_actions: int
    demo_mode: bool
    estimates_note: str
    source_note: str

    def to_dict(self) -> dict[str, object]:
        return {
            "incidents_ingested": self.incidents_ingested,
            "incidents_linked_to_ai_changes": self.incidents_linked_to_ai_changes,
            "incidents_ai_change_likely": self.incidents_ai_change_likely,
            "incidents_ai_change_unlikely": self.incidents_ai_change_unlikely,
            "incidents_insufficient_evidence": self.incidents_insufficient_evidence,
            "failure_modes_by_bucket": dict(self.failure_modes_by_bucket),
            "recovery_plans_generated": self.recovery_plans_generated,
            "recovery_verified": self.recovery_verified,
            "postmortems_generated": self.postmortems_generated,
            "followups_generated": self.followups_generated,
            "policy_updates_generated": self.policy_updates_generated,
            "mean_time_to_detection_bucket": self.mean_time_to_detection_bucket,
            "mean_time_to_recovery_bucket": self.mean_time_to_recovery_bucket,
            "change_failure_rate_ai_bucket": self.change_failure_rate_ai_bucket,
            "rework_rate_ai_bucket": self.rework_rate_ai_bucket,
            "recurrence_prevention_actions": self.recurrence_prevention_actions,
            "demo_mode": self.demo_mode,
            "estimates_note": self.estimates_note,
            "source_note": self.source_note,
        }


def compute_incident_metrics(repo_root: Path) -> IncidentMetrics:
    base = repo_root / ".codetrials" / "incidents"
    incidents_dir = base / "incidents"
    evidence_dir = base / "evidence"
    signals = _load_signals(incidents_dir)
    incident_ids = tuple(signal.incident_id for signal in signals)
    attributions = {
        incident_id: _load_attribution(evidence_dir / f"{incident_id}-attribution.json")
        for incident_id in incident_ids
    }
    classifications = {
        incident_id: _load_classification(
            evidence_dir / f"{incident_id}-failure-classification.json"
        )
        for incident_id in incident_ids
    }
    failure_modes = Counter(
        classification.primary_category
        for classification in classifications.values()
        if classification is not None
    )
    plans = _count_existing(evidence_dir, incident_ids, "recovery-plan", "json")
    verifications = [
        _load_recovery_verification(evidence_dir / f"{incident_id}-recovery-verification.json")
        for incident_id in incident_ids
    ]
    followups = [
        load_followups_file(path)
        for incident_id in incident_ids
        if (path := evidence_dir / f"{incident_id}-followups.json").is_file()
    ]
    followup_tasks = sum(len(item.tasks) for item in followups)
    policy_updates = _count_existing(evidence_dir, incident_ids, "policy-update-plan", "json")
    likely = sum(
        1
        for attribution in attributions.values()
        if attribution is not None
        and attribution.classification in {"likely", "confirmed_by_fixture"}
    )
    possible_or_likely = sum(
        1
        for attribution in attributions.values()
        if attribution is not None
        and attribution.classification in {"possible", "likely", "confirmed_by_fixture"}
    )
    unlikely = sum(
        1
        for attribution in attributions.values()
        if attribution is not None and attribution.classification == "unlikely"
    )
    insufficient = sum(
        1
        for attribution in attributions.values()
        if attribution is not None and attribution.classification == "insufficient_evidence"
    )
    recurrence_actions = followup_tasks + policy_updates
    demo = not signals
    return IncidentMetrics(
        incidents_ingested=len(signals),
        incidents_linked_to_ai_changes=possible_or_likely,
        incidents_ai_change_likely=likely,
        incidents_ai_change_unlikely=unlikely,
        incidents_insufficient_evidence=insufficient,
        failure_modes_by_bucket=dict(sorted(failure_modes.items())),
        recovery_plans_generated=plans,
        recovery_verified=sum(
            1
            for verification in verifications
            if verification is not None and verification.recovered
        ),
        postmortems_generated=_count_existing(evidence_dir, incident_ids, "postmortem", "md"),
        followups_generated=len(followups),
        policy_updates_generated=policy_updates,
        mean_time_to_detection_bucket=_mean_duration_bucket(
            _duration_minutes(signal.started_at, signal.detected_at) for signal in signals
        ),
        mean_time_to_recovery_bucket=_mean_duration_bucket(
            _duration_minutes(signal.started_at, signal.resolved_at)
            for signal in signals
            if signal.resolved_at is not None
        ),
        change_failure_rate_ai_bucket=_rate_bucket(likely, len(signals), estimated=True),
        rework_rate_ai_bucket=_rate_bucket(recurrence_actions, len(signals), estimated=True),
        recurrence_prevention_actions=recurrence_actions,
        demo_mode=demo,
        estimates_note=(
            "Rate buckets are local estimates from incident artifacts, not production "
            "customer or revenue measurements."
        ),
        source_note=(
            "Metrics are computed from local .codetrials/incidents artifacts only."
            if not demo
            else "Demo mode: no local incident artifacts were found; counts are honest zeros."
        ),
    )


def incident_metrics_json(metrics: IncidentMetrics) -> str:
    return json.dumps(metrics.to_dict(), indent=2, sort_keys=True) + "\n"


def incident_metrics_markdown(metrics: IncidentMetrics) -> str:
    data = metrics.to_dict()
    lines = ["# Incident metrics", ""]
    if metrics.demo_mode:
        lines.append("_Demo mode: no local incident artifacts found._")
        lines.append("")
    lines.append(f"_Estimates: {metrics.estimates_note}_")
    lines.append("")
    for key, value in data.items():
        if key in {"failure_modes_by_bucket", "demo_mode", "estimates_note", "source_note"}:
            continue
        lines.append(f"- {key}: {value}")
    lines.append(
        "- failure_modes_by_bucket: "
        + (json.dumps(metrics.failure_modes_by_bucket, sort_keys=True) or "{}")
    )
    lines.append(f"- source_note: {metrics.source_note}")
    return "\n".join(lines) + "\n"


def incident_metrics_report_html(metrics: IncidentMetrics) -> str:
    rows: list[str] = []
    for key, value in metrics.to_dict().items():
        rendered = json.dumps(value, sort_keys=True) if isinstance(value, dict) else str(value)
        rows.append(
            "<tr>"
            f"<th>{html.escape(key)}</th>"
            f"<td>{html.escape(rendered)}</td>"
            "</tr>"
        )
    banner = (
        "<p><strong>Demo mode:</strong> no local incident artifacts found.</p>"
        if metrics.demo_mode
        else ""
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials incident metrics</title></head><body>"
        "<h1>CodeTrials incident metrics</h1>"
        f"{banner}"
        f"<p>{html.escape(metrics.source_note)}</p>"
        f"<p><strong>Estimates:</strong> {html.escape(metrics.estimates_note)}</p>"
        "<p>No production, customer, or revenue metrics are fabricated or inferred.</p>"
        "<table><tbody>"
        + "".join(rows)
        + "</tbody></table></body></html>"
    )


def _load_signals(incidents_dir: Path) -> tuple[IncidentSignal, ...]:
    if not incidents_dir.is_dir():
        return ()
    signals: list[IncidentSignal] = []
    for path in sorted(incidents_dir.glob("*.json")):
        try:
            signals.append(load_incident_signal_file(path))
        except ValueError:
            continue
    return tuple(signals)


def _load_attribution(path: Path) -> IncidentAttribution | None:
    try:
        return load_attribution_file(path)
    except (OSError, ValueError):
        return None


def _load_classification(path: Path) -> IncidentFailureClassification | None:
    try:
        return load_failure_classification_file(path)
    except (OSError, ValueError):
        return None


def _load_recovery_verification(path: Path):
    try:
        return load_recovery_verification_file(path)
    except (OSError, ValueError):
        return None


def _count_existing(
    evidence_dir: Path,
    incident_ids: tuple[str, ...],
    stem: str,
    suffix: str,
) -> int:
    return sum(
        1
        for incident_id in incident_ids
        if (evidence_dir / f"{incident_id}-{stem}.{suffix}").is_file()
    )


def _duration_minutes(start: str, end: str | None) -> float | None:
    if end is None:
        return None
    try:
        start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        return None
    return max(0.0, (end_dt - start_dt).total_seconds() / 60.0)


def _mean_duration_bucket(values: Iterable[float | None]) -> str:
    numbers = [value for value in values if value is not None]
    if not numbers:
        return "unknown"
    mean = sum(numbers) / len(numbers)
    if mean < 5:
        return "under_5m"
    if mean < 30:
        return "under_30m"
    if mean < 120:
        return "under_2h"
    return "over_2h"


def _rate_bucket(numerator: int, denominator: int, *, estimated: bool) -> str:
    suffix = "_estimate" if estimated else ""
    if denominator <= 0:
        return f"unknown{suffix}"
    ratio = numerator / denominator
    if ratio == 0:
        return f"none{suffix}"
    if ratio < 0.25:
        return f"low{suffix}"
    if ratio < 0.75:
        return f"medium{suffix}"
    return f"high{suffix}"
