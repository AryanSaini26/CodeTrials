"""Deterministic console benchmark suite (Phase 24).

Each scenario asserts a specific, source-free outcome of the console state pipeline and reports
whether the observed outcome matched the expected one. Results are honestly labeled local/demo.
Public artifacts exclude forbidden data.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.console.common import find_forbidden_keys
from codetrials.console.demo_state import build_demo_state
from codetrials.console.evidence import verify_linked_proofs
from codetrials.console.reasons import risk_rank
from codetrials.console.schema import validate_state
from codetrials.console.state import Artifacts

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "full-console-state-valid",
    "partial-console-state-valid",
    "missing-sensor-warning",
    "sessions-risk-sort",
    "incidents-critical-first",
    "trust-gaps-visible",
    "proofs-valid",
    "proofs-tampered",
    "privacy-forbidden-field-rejected",
    "demo-state-deterministic",
)

_MVP_GROUPS: dict[str, tuple[str, ...]] = {
    "state-mvp": ("full-console-state-valid", "partial-console-state-valid",
                  "missing-sensor-warning"),
    "sessions-mvp": ("sessions-risk-sort",),
    "incidents-mvp": ("incidents-critical-first",),
    "trust-mvp": ("trust-gaps-visible",),
    "evidence-mvp": ("proofs-valid", "proofs-tampered"),
}


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    expected: str
    observed: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched,
                "expected": self.expected, "observed": self.observed}


def _signed(payload: dict[str, object]) -> dict[str, object]:
    from codetrials.console.common import sign_canonical

    body = {k: v for k, v in payload.items() if k != "signature"}
    return {**body, "signature": sign_canonical(body)}


def _run_scenario(scenario: str) -> BenchmarkCase:
    if scenario == "full-console-state-valid":
        state = build_demo_state("github-mcp-ci-agent-trace")
        observed = "valid" if validate_state(state)["valid"] else "invalid"
        return BenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "partial-console-state-valid":
        state = build_demo_state("privacy-rejection")
        observed = "valid" if validate_state(state)["valid"] else "invalid"
        return BenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "missing-sensor-warning":
        proofs = verify_linked_proofs({})
        observed = str(proofs["state"])
        return BenchmarkCase(
            scenario, observed == "console_evidence_incomplete",
            "console_evidence_incomplete", observed)
    if scenario == "sessions-risk-sort":
        sessions = cast(
            "list[dict[str, object]]", build_demo_state("github-mcp-ci-agent-trace")["sessions"])
        ranks = [risk_rank(str(s["risk_bucket"])) for s in sessions]
        observed = "sorted" if ranks == sorted(ranks, reverse=True) else "unsorted"
        return BenchmarkCase(scenario, observed == "sorted", "sorted", observed)
    if scenario == "incidents-critical-first":
        incidents = cast(
            "list[dict[str, object]]", build_demo_state("risky-agent-session")["incidents"])
        observed = str(incidents[0]["severity_bucket"]) if incidents else "none"
        return BenchmarkCase(scenario, observed == "critical", "critical", observed)
    if scenario == "trust-gaps-visible":
        trust = cast(
            "dict[str, object]", build_demo_state("trust-governance-review")["trust"])
        observed = str(trust["critical_gap_count"])
        return BenchmarkCase(scenario, observed == "1", "1", observed)
    if scenario == "proofs-valid":
        area_files: Artifacts = {"sensor": {"sensor-proof.json": _signed(
            {"proof_id": "p", "sensor_state": "ready"})}}
        observed = str(verify_linked_proofs(area_files)["state"])
        return BenchmarkCase(
            scenario, observed == "console_proofs_valid", "console_proofs_valid", observed)
    if scenario == "proofs-tampered":
        state = build_demo_state("proof-tamper")
        observed = str(cast("dict[str, object]", state["proofs"])["state"])
        return BenchmarkCase(
            scenario, observed == "console_proofs_invalid", "console_proofs_invalid", observed)
    if scenario == "privacy-forbidden-field-rejected":
        state = build_demo_state("github-mcp-ci-agent-trace")
        observed = "clean" if find_forbidden_keys(state) == [] else "leak"
        return BenchmarkCase(scenario, observed == "clean", "clean", observed)
    if scenario == "demo-state-deterministic":
        first = _strip(build_demo_state("risky-agent-session"))
        second = _strip(build_demo_state("risky-agent-session"))
        observed = "same" if first == second else "diff"
        return BenchmarkCase(scenario, observed == "same", "same", observed)
    return BenchmarkCase(scenario, False, "known", "unknown")


def _strip(state: dict[str, object]) -> str:
    import json

    copy = dict(state)
    copy.pop("generated_at", None)
    return json.dumps(copy, sort_keys=True, default=str)


def run_benchmark(target: str = "all") -> list[BenchmarkCase]:
    if target in _MVP_GROUPS:
        scenarios = _MVP_GROUPS[target]
    elif target == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif target in BENCHMARK_SCENARIOS:
        scenarios = (target,)
    else:
        return []
    return [_run_scenario(scenario) for scenario in scenarios]


def render_report(cases: list[BenchmarkCase]) -> str:
    matched = sum(1 for case in cases if case.matched)
    rows = "".join(
        f"<tr><td>{case.scenario}</td><td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{case.expected}</td><td>{case.observed}</td></tr>"
        for case in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Console benchmark</title></head><body>"
        "<h1>CodeTrials console benchmark (local demo)</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
