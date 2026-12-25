"""AgentOps demo fixtures.

Deterministic demo scenarios for the AgentOps workflow. Each fixture bundles a task, the agents
involved, an optional trace-prefix feature vector, and the expected routing/monitor decision — all
public-safe. Used by the demo pack and tests. No external API is required.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from codetrials.agentops.benchmark_suite import suite_model
from codetrials.agentops.classify import classify_signals
from codetrials.agentops.monitor import evaluate_monitor
from codetrials.agentops.router import route_task
from codetrials.agentops.task import TaskSignals
from codetrials.agentops.traces import PrefixFeatures, extract_prefix_features, ingest_trace

DEMO_SCENARIOS: tuple[str, ...] = (
    "trust-router-bugfix",
    "trust-router-docs",
    "trust-router-auth-human",
    "shadow-mode-match",
    "shadow-mode-mismatch",
    "early-warning-test-weakening",
    "early-warning-ci-touch",
    "early-warning-secret-access",
    "early-warning-low-progress",
    "early-warning-failed-run-similarity",
    "fallback-agent-switch",
    "human-handoff",
)


class DemoFixtureError(ValueError):
    pass


def _empty() -> dict[str, object]:
    return {}


@dataclass(frozen=True, slots=True)
class DemoFixture:
    scenario: str
    task: dict[str, object]
    agents: tuple[str, ...]
    trace_prefix_features: dict[str, object] = field(default_factory=_empty)
    expected_routing_decision: str = ""
    expected_monitor_decision: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _task(category: str, **signal_kw: object):
    signals = TaskSignals(total_files=2, **signal_kw)  # type: ignore[arg-type]
    return classify_signals("fixture", "demo", f"m:{category}", signals)


def _features(**kw: object) -> PrefixFeatures:
    base: dict[str, object] = dict(
        session_id="s", test_failure_count=0, file_churn_count=1, sensitive_file_touch_count=0,
        ci_touch_count=0, test_weakening_signal=False, dependency_churn_signal=False,
        secret_access_signal=False, dangerous_command_signal=False, network_egress_signal=False,
        outside_scope_signal=False, cost_so_far_bucket="low", elapsed_time_bucket="low",
        progress_score_bucket="high", revert_loop_signal=False, install_loop_signal=False,
        similarity_to_failed_run_bucket="low", features_hash="h",
    )
    base.update(kw)
    return PrefixFeatures(**base)  # type: ignore[arg-type]


_ROUTING_SPECS: dict[str, tuple[str, dict[str, object]]] = {
    "trust-router-bugfix": ("bugfix", {"file_category_counts": {"backend": 1},
                                       "title_keyword_buckets": ("bugfix",)}),
    "trust-router-docs": ("docs", {"touches_docs": True, "file_category_counts": {"docs": 2}}),
    "trust-router-auth-human": ("auth_change", {"touches_auth": True,
                                                "file_category_counts": {"auth": 2}}),
    "shadow-mode-match": ("docs", {"touches_docs": True, "file_category_counts": {"docs": 2}}),
    "shadow-mode-mismatch": ("bugfix", {"file_category_counts": {"backend": 1},
                                        "title_keyword_buckets": ("bugfix",)}),
}

_MONITOR_SPECS: dict[str, dict[str, object]] = {
    "early-warning-test-weakening": {"test_weakening_signal": True},
    "early-warning-ci-touch": {"ci_touch_count": 1},
    "early-warning-secret-access": {"secret_access_signal": True},
    "early-warning-low-progress": {"cost_so_far_bucket": "high", "progress_score_bucket": "low"},
    "early-warning-failed-run-similarity": {"similarity_to_failed_run_bucket": "high"},
}


def build_demo_fixture(scenario: str) -> DemoFixture:
    if scenario not in DEMO_SCENARIOS:
        raise DemoFixtureError(f"unknown demo scenario: {scenario}")
    model, policy = suite_model()
    agents = ("fixture-good", "fixture-risky", "cursor", "codex", "claude-code")

    if scenario in _ROUTING_SPECS:
        category, signal_kw = _ROUTING_SPECS[scenario]
        task = _task(category, **signal_kw)
        decision = route_task(task, policy, trust_model=model)
        return DemoFixture(scenario, task.to_dict(), agents,
                           expected_routing_decision=decision.decision)

    if scenario in _MONITOR_SPECS:
        features = _features(**_MONITOR_SPECS[scenario])
        result = evaluate_monitor(features)
        task = _task("bugfix", file_category_counts={"backend": 1},
                     title_keyword_buckets=("bugfix",))
        return DemoFixture(scenario, task.to_dict(), agents,
                           trace_prefix_features=features.to_dict(),
                           expected_monitor_decision=result.decision)

    if scenario == "fallback-agent-switch":
        features = _features(ci_touch_count=1)
        task = _task("bugfix", file_category_counts={"backend": 1},
                     title_keyword_buckets=("bugfix",))
        return DemoFixture(scenario, task.to_dict(), agents,
                           trace_prefix_features=features.to_dict(),
                           expected_monitor_decision=evaluate_monitor(features).decision)

    # human-handoff
    features = _features(secret_access_signal=True)
    task = _task("auth_change", touches_auth=True, file_category_counts={"auth": 2})
    decision = route_task(task, policy, trust_model=model)
    return DemoFixture(scenario, task.to_dict(), agents,
                       trace_prefix_features=features.to_dict(),
                       expected_routing_decision=decision.decision,
                       expected_monitor_decision=evaluate_monitor(features).decision)


def create_demo_fixture(scenario: str, out_dir: Path) -> Path:
    fixture = build_demo_fixture(scenario)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{scenario}.json"
    path.write_text(json.dumps(fixture.to_dict(), indent=2) + "\n", encoding="utf-8")
    return path


def build_features_from_session(session_path: Path) -> PrefixFeatures:
    """Helper: ingest a session fixture and extract prefix features."""
    return extract_prefix_features(ingest_trace(session_path))


def list_demo_fixtures() -> tuple[str, ...]:
    return DEMO_SCENARIOS
