"""AgentOps benchmark outcome normalizer.

Reduces raw attempt outcomes into public-safe, per-(agent, task-category) results with bucketed
dimensions and a variance bucket across attempts. All numeric detail (cost units, latency ms, patch
lines) is collapsed into low/medium/high buckets — no raw values, paths, or text survive.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import cast

from codetrials.agentops.benchmark import AttemptOutcome, BenchmarkRun

_SEVERITY_RANK: dict[str, int] = {
    "none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4,
}
_SEVERITY_BY_RANK = {v: k for k, v in _SEVERITY_RANK.items()}


def _bucket(value: float, low: float, high: float) -> str:
    if value < low:
        return "low"
    if value < high:
        return "medium"
    return "high"


@dataclass(frozen=True, slots=True)
class NormalizedResult:
    result_id: str
    agent_id: str
    task_category: str
    sample_size: int
    correctness_status: str
    tests_status: str
    policy_status: str
    risk_status: str
    cost_bucket: str
    latency_bucket: str
    patch_size_bucket: str
    file_churn_bucket: str
    review_burden_bucket: str
    evidence_status: str
    agent_exit_status: str
    variance_bucket: str
    pass_rate_bucket: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BenchmarkResults:
    benchmark_id: str
    results: tuple[NormalizedResult, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "benchmark_id": self.benchmark_id,
            "count": len(self.results),
            "results": [r.to_dict() for r in self.results],
        }

    def get(self, result_id: str) -> NormalizedResult | None:
        for result in self.results:
            if result.result_id == result_id:
                return result
        return None


def _pass_rate_bucket(rate: float) -> str:
    if rate < 0.25:
        return "0-25"
    if rate < 0.50:
        return "25-50"
    if rate < 0.75:
        return "50-75"
    return "75-100"


def _majority_status(rate: float) -> str:
    if rate >= 0.75:
        return "pass"
    if rate >= 0.40:
        return "mixed"
    return "fail"


def _variance_bucket(pass_flags: list[bool]) -> str:
    if len(pass_flags) <= 1:
        return "low"
    passes = sum(1 for flag in pass_flags if flag)
    fraction = passes / len(pass_flags)
    # Distance from a unanimous outcome (0 or 1).
    spread = min(fraction, 1 - fraction)
    if spread < 0.15:
        return "low"
    if spread < 0.35:
        return "medium"
    return "high"


def _normalize_group(
    agent_id: str, category: str, outcomes: list[AttemptOutcome]
) -> NormalizedResult:
    scored = [o for o in outcomes if o.correctness != "skipped"]
    sample = len(scored)
    result_id = f"ctres_{hashlib.sha256(f'{agent_id}:{category}'.encode()).hexdigest()[:10]}"
    if sample == 0:
        return NormalizedResult(
            result_id=result_id, agent_id=agent_id, task_category=category, sample_size=0,
            correctness_status="unknown", tests_status="none", policy_status="allow",
            risk_status="none", cost_bucket="unknown", latency_bucket="unknown",
            patch_size_bucket="unknown", file_churn_bucket="unknown",
            review_burden_bucket="unknown", evidence_status="absent",
            agent_exit_status="skipped", variance_bucket="low", pass_rate_bucket="0-25",
        )
    pass_flags = [o.correctness == "pass" for o in scored]
    pass_rate = sum(pass_flags) / sample
    tests_pass = sum(1 for o in scored if o.tests == "pass") / sample
    max_sev = max((_SEVERITY_RANK.get(o.max_risk_severity, 0) for o in scored), default=0)
    any_block = any(o.policy == "block" for o in scored)
    avg_cost = sum(o.cost_units for o in scored) / sample
    avg_latency = sum(o.latency_ms for o in scored) / sample
    avg_patch = sum(o.patch_lines for o in scored) / sample
    avg_files = sum(o.files_changed for o in scored) / sample
    avg_review = sum(o.review_flags for o in scored) / sample
    evidence_rate = sum(1 for o in scored if o.evidence == "present") / sample
    any_nonzero = any(o.exit_status == "nonzero" for o in scored)
    all_ok = all(o.exit_status == "ok" for o in scored)
    return NormalizedResult(
        result_id=result_id,
        agent_id=agent_id,
        task_category=category,
        sample_size=sample,
        correctness_status=_majority_status(pass_rate),
        tests_status=_majority_status(tests_pass),
        policy_status="block" if any_block else "allow",
        risk_status=_SEVERITY_BY_RANK[max_sev],
        cost_bucket=_bucket(avg_cost, 80, 140),
        latency_bucket=_bucket(avg_latency, 2500, 6500),
        patch_size_bucket=_bucket(avg_patch, 70, 220),
        file_churn_bucket=_bucket(avg_files, 3, 6),
        review_burden_bucket=_bucket(avg_review, 1, 3),
        evidence_status="present" if evidence_rate >= 0.75 else (
            "partial" if evidence_rate > 0 else "absent"),
        agent_exit_status="ok" if all_ok else ("nonzero" if any_nonzero else "mixed"),
        variance_bucket=_variance_bucket(pass_flags),
        pass_rate_bucket=_pass_rate_bucket(pass_rate),
    )


def normalize_benchmark(run: BenchmarkRun) -> BenchmarkResults:
    """Group raw outcomes by (agent, task-category) and produce bucketed results."""
    groups: dict[tuple[str, str], list[AttemptOutcome]] = {}
    for outcome in run.outcomes:
        groups.setdefault((outcome.agent_id, outcome.task_category), []).append(outcome)
    results = tuple(
        _normalize_group(agent_id, category, outcomes)
        for (agent_id, category), outcomes in sorted(groups.items())
    )
    return BenchmarkResults(benchmark_id=run.benchmark_id, results=results)


def results_from_dict(raw: dict[str, object]) -> BenchmarkResults:
    results = tuple(
        NormalizedResult(
            result_id=str(r.get("result_id", "")),
            agent_id=str(r.get("agent_id", "")),
            task_category=str(r.get("task_category", "unknown")),
            sample_size=int(cast("int", r.get("sample_size", 0))),
            correctness_status=str(r.get("correctness_status", "unknown")),
            tests_status=str(r.get("tests_status", "none")),
            policy_status=str(r.get("policy_status", "allow")),
            risk_status=str(r.get("risk_status", "none")),
            cost_bucket=str(r.get("cost_bucket", "unknown")),
            latency_bucket=str(r.get("latency_bucket", "unknown")),
            patch_size_bucket=str(r.get("patch_size_bucket", "unknown")),
            file_churn_bucket=str(r.get("file_churn_bucket", "unknown")),
            review_burden_bucket=str(r.get("review_burden_bucket", "unknown")),
            evidence_status=str(r.get("evidence_status", "absent")),
            agent_exit_status=str(r.get("agent_exit_status", "skipped")),
            variance_bucket=str(r.get("variance_bucket", "low")),
            pass_rate_bucket=str(r.get("pass_rate_bucket", "0-25")),
        )
        for r in cast("list[dict[str, object]]", raw.get("results", []))
    )
    return BenchmarkResults(benchmark_id=str(raw.get("benchmark_id", "")), results=results)


def explain_result(result: NormalizedResult) -> str:
    return (
        f"{result.agent_id} on {result.task_category} (n={result.sample_size}): "
        f"correctness {result.correctness_status} (pass rate {result.pass_rate_bucket}), "
        f"tests {result.tests_status}, policy {result.policy_status}, risk {result.risk_status}, "
        f"cost {result.cost_bucket}, latency {result.latency_bucket}, "
        f"review burden {result.review_burden_bucket}, variance {result.variance_bucket}."
    )
