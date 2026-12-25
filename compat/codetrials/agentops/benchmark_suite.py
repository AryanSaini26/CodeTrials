"""AgentOps deterministic benchmark suite.

Fixture-driven scenarios that exercise the AgentOps pipeline end to end (routing, early-warning,
fallback, handoff) and assert the expected decision for each. Fully offline and reproducible; no
external API is required.
"""

from __future__ import annotations

import html
from dataclasses import asdict, dataclass

from codetrials.agentops.classify import classify_signals
from codetrials.agentops.fallback import build_fallback_plan
from codetrials.agentops.monitor import evaluate_monitor
from codetrials.agentops.normalize import BenchmarkResults, NormalizedResult
from codetrials.agentops.router import route_task
from codetrials.agentops.routing_policy import compile_policy
from codetrials.agentops.task import Task, TaskSignals
from codetrials.agentops.traces import PrefixFeatures
from codetrials.agentops.trust import build_trust_model

SCENARIOS: tuple[str, ...] = (
    "docs-agent-selection",
    "bugfix-agent-selection",
    "auth-human-required",
    "dependency-strict-guardrails",
    "insufficient-evidence-shadow-only",
    "test-weakening-early-warning",
    "ci-touch-early-warning",
    "secret-access-block",
    "low-progress-high-cost-warning",
    "similar-failed-run-pause",
    "fallback-agent-switch",
    "human-handoff",
)


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    kind: str
    expected: str
    actual: str
    matched: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _result(agent: str, category: str, **kw: object) -> NormalizedResult:
    base: dict[str, object] = dict(
        result_id=f"ctres_{agent}_{category}", agent_id=agent, task_category=category,
        sample_size=5, correctness_status="pass", tests_status="pass", policy_status="allow",
        risk_status="none", cost_bucket="low", latency_bucket="low", patch_size_bucket="low",
        file_churn_bucket="low", review_burden_bucket="low", evidence_status="present",
        agent_exit_status="ok", variance_bucket="low", pass_rate_bucket="75-100",
    )
    base.update(kw)
    return NormalizedResult(**base)  # type: ignore[arg-type]


def _model():
    results = BenchmarkResults("ctbench_suite", (
        _result("claude-code", "docs"),
        _result("codex", "docs", pass_rate_bucket="50-75"),
        _result("cursor", "bugfix"),
        _result("codex", "bugfix", pass_rate_bucket="50-75"),
        _result("codex", "test_generation"),
        _result("claude-code", "auth_change"),
        _result("codex", "dependency_update"),
    ))
    model = build_trust_model(results, repo_ref_hash="suite")
    return model, compile_policy(model)


def suite_model():
    """Public accessor for the shared suite trust model and compiled policy."""
    return _model()


def _task(category: str, **signal_kw: object) -> Task:
    signals = TaskSignals(total_files=2, **signal_kw)  # type: ignore[arg-type]
    return classify_signals("fixture", "suite", f"m:{category}", signals)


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


def run_scenario(name: str) -> BenchmarkCase:
    model, policy = _model()
    if name == "docs-agent-selection":
        d = route_task(_task("docs", touches_docs=True,
                             file_category_counts={"docs": 2}), policy, trust_model=model)
        return BenchmarkCase(name, "routing", "route_to_agent", d.decision,
                             d.decision == "route_to_agent")
    if name == "bugfix-agent-selection":
        d = route_task(_task("bugfix", file_category_counts={"backend": 1},
                             title_keyword_buckets=("bugfix",)), policy, trust_model=model)
        return BenchmarkCase(name, "routing", "route_to_agent", d.decision,
                             d.decision in {"route_to_agent", "route_to_fallback"})
    if name == "auth-human-required":
        d = route_task(_task("auth_change", touches_auth=True,
                             file_category_counts={"auth": 2}), policy, trust_model=model)
        return BenchmarkCase(name, "routing", "route_to_human", d.decision,
                             d.decision == "route_to_human")
    if name == "dependency-strict-guardrails":
        d = route_task(_task("dependency_update", touches_dependencies=True,
                             file_category_counts={"dependency": 2}), policy, trust_model=model)
        matched = "appsec_validation_required" in d.required_guardrails or \
            d.decision == "route_shadow_only"
        return BenchmarkCase(name, "routing", "strict_guardrails",
                             ",".join(d.required_guardrails) or d.decision, matched)
    if name == "insufficient-evidence-shadow-only":
        d = route_task(_task("performance", file_category_counts={"backend": 1},
                             title_keyword_buckets=("performance",)), policy, trust_model=model)
        return BenchmarkCase(name, "routing", "route_shadow_only", d.decision,
                             d.decision == "route_shadow_only")
    if name == "test-weakening-early-warning":
        r = evaluate_monitor(_features(test_weakening_signal=True))
        return BenchmarkCase(name, "monitor", "monitor_pause", r.decision,
                             r.decision == "monitor_pause")
    if name == "ci-touch-early-warning":
        r = evaluate_monitor(_features(ci_touch_count=1))
        return BenchmarkCase(name, "monitor", "monitor_warn", r.decision,
                             r.decision == "monitor_warn")
    if name == "secret-access-block":
        r = evaluate_monitor(_features(secret_access_signal=True))
        return BenchmarkCase(name, "monitor", "monitor_block", r.decision,
                             r.decision == "monitor_block")
    if name == "low-progress-high-cost-warning":
        r = evaluate_monitor(_features(cost_so_far_bucket="high", progress_score_bucket="low"))
        return BenchmarkCase(name, "monitor", "monitor_warn", r.decision,
                             r.decision == "monitor_warn")
    if name == "similar-failed-run-pause":
        r = evaluate_monitor(_features(similarity_to_failed_run_bucket="high"))
        return BenchmarkCase(name, "monitor", "monitor_pause", r.decision,
                             r.decision == "monitor_pause")
    if name == "fallback-agent-switch":
        plan = build_fallback_plan(
            {"preferred_agent": "cursor", "fallback_agent": "codex"},
            {"session_id": "s", "decision": "monitor_switch_agent", "reason_codes": []})
        return BenchmarkCase(name, "fallback", "switch_to_fallback", plan.strategy,
                             plan.strategy == "switch_to_fallback")
    if name == "human-handoff":
        plan = build_fallback_plan(
            {"preferred_agent": "cursor", "fallback_agent": ""},
            {"session_id": "s", "decision": "monitor_block", "reason_codes": []})
        return BenchmarkCase(name, "fallback", "human_handoff", plan.strategy,
                             plan.strategy == "human_handoff")
    raise ValueError(f"unknown scenario: {name}")


def run_agentops_benchmark(name: str = "all") -> list[BenchmarkCase]:
    scenarios = SCENARIOS if name == "all" else (name,)
    return [run_scenario(scenario) for scenario in scenarios]


def benchmark_report_html(cases: list[BenchmarkCase]) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(c.scenario)}</td><td>{html.escape(c.kind)}</td>"
        f"<td>{html.escape(c.expected)}</td><td>{html.escape(c.actual)}</td>"
        f"<td>{'PASS' if c.matched else 'FAIL'}</td></tr>"
        for c in cases
    )
    passed = sum(1 for c in cases if c.matched)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentOps benchmark suite</title></head><body>"
        "<h1>AgentOps benchmark suite</h1>"
        f"<p>{passed}/{len(cases)} scenarios matched expected decisions. Demo data.</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Kind</th><th>Expected</th>"
        f"<th>Actual</th><th>Result</th></tr>{rows}</table></body></html>\n"
    )
