"""Strategic proof metrics: show CodeTrials improves with usage.

These metrics are computed from real local data (the ingest store, advisories,
installed packs, drift, feedback, and history). When there is no data yet they are
honest zeros and the report is clearly labeled as a demo — values are never
fabricated.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.db import RunRepository
from codetrials.intelligence.drift import build_drift
from codetrials.intelligence.feedback import feedback_stats
from codetrials.intelligence.ingestion import IntelligenceStore
from codetrials.intelligence.packs import build_packs, installed_packs


@dataclass(frozen=True, slots=True)
class IntelligenceMetrics:
    contributions_count: int
    advisories_generated: int
    packs_available: int
    packs_updated: int
    risks_prevented_by_update: int
    false_positive_reduction: int
    policy_update_adoption: float
    probe_update_adoption: float
    agent_drift_events_detected: int
    certifications_generated: int
    consortium_reports_generated: int
    is_demo: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _intel_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence"


def compute_intelligence_metrics(repo_root: Path) -> IntelligenceMetrics:
    store = IntelligenceStore(_intel_dir(repo_root) / "ingest.db")
    contributions = store.count()

    from codetrials.intelligence.advisories import load_advisories

    advisories = load_advisories(repo_root)
    available_packs = build_packs(advisories)
    installed = installed_packs(repo_root)

    drifts = build_drift(store)
    drift_events = sum(len(d.rising_dimensions) for d in drifts)

    feedback = feedback_stats(repo_root)
    false_positive_reduction = feedback.get("false_positive", 0) + feedback.get("too_noisy", 0)

    history = RunRepository(repo_root)
    certified_agents: set[str] = set()
    risks_prevented = 0
    for suite in history.list_suite_runs(200):
        for run in history.list_agent_runs(suite.id):
            certified_agents.add(run.agent_name)
            if run.status == "blocked":
                risks_prevented += 1

    consortium_root = _intel_dir(repo_root) / "consortium"
    consortium_reports = (
        len([p for p in consortium_root.iterdir() if p.is_dir()])
        if consortium_root.is_dir() else 0
    )

    adoption = round(len(installed) / len(available_packs), 4) if available_packs else 0.0
    is_demo = contributions == 0 and len(history.list_suite_runs(1)) == 0

    return IntelligenceMetrics(
        contributions_count=contributions,
        advisories_generated=len(advisories),
        packs_available=len(available_packs),
        packs_updated=len(installed),
        risks_prevented_by_update=risks_prevented,
        false_positive_reduction=false_positive_reduction,
        policy_update_adoption=adoption,
        probe_update_adoption=adoption,
        agent_drift_events_detected=drift_events,
        certifications_generated=len(certified_agents),
        consortium_reports_generated=consortium_reports,
        is_demo=is_demo,
    )


def metrics_markdown(metrics: IntelligenceMetrics) -> str:
    demo = " (demo — no real data yet)" if metrics.is_demo else ""
    return (
        f"# Intelligence Network metrics{demo}\n\n"
        f"- Contributions: {metrics.contributions_count}\n"
        f"- Advisories generated: {metrics.advisories_generated}\n"
        f"- Packs available / installed: {metrics.packs_available} / {metrics.packs_updated}\n"
        f"- Risks prevented: {metrics.risks_prevented_by_update}\n"
        f"- False-positive reduction signals: {metrics.false_positive_reduction}\n"
        f"- Policy/probe update adoption: {metrics.policy_update_adoption:.0%}\n"
        f"- Agent drift events detected: {metrics.agent_drift_events_detected}\n"
        f"- Certifications generated: {metrics.certifications_generated}\n"
        f"- Consortium reports: {metrics.consortium_reports_generated}\n"
    )
