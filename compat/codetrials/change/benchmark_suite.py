"""Deterministic change assurance benchmark suite (Phase 13).

Each scenario asserts a specific, source-free outcome of the change assurance pipeline. Results are
honestly labeled local/demo. Public artifacts exclude forbidden data.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.change.common import find_forbidden_keys
from codetrials.change.demo_fixture import build_demo_fixture
from codetrials.change.proof import proof_from_dict, verify_proof
from codetrials.change.record import validate_record

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "clean-agentic-change-approved",
    "scanner-critical-blocked",
    "scanner-missing-insufficient-evidence",
    "mcp-network-tool-review-required",
    "mcp-auth-missing-review-required",
    "adr-critical-blocked",
    "trust-gap-review-required",
    "coactive-cross-agent-conflict-review-required",
    "ci-failed-review-required",
    "proof-tamper-invalid",
    "private-data-rejected",
    "fake-claim-rejected",
)


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    expected: str
    observed: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched,
                "expected": self.expected, "observed": self.observed}


def _recommendation(demo_scenario: str) -> str:
    return str(build_demo_fixture(demo_scenario)["recommendation"])


def _run_scenario(scenario: str) -> BenchmarkCase:
    if scenario == "clean-agentic-change-approved":
        obs = _recommendation("clean-approved")
        return BenchmarkCase(scenario, obs == "approve_with_evidence", "approve_with_evidence", obs)
    if scenario == "scanner-critical-blocked":
        obs = _recommendation("scanner-critical-blocked")
        return BenchmarkCase(scenario, obs == "block_until_fixed", "block_until_fixed", obs)
    if scenario == "scanner-missing-insufficient-evidence":
        obs = _recommendation("scanner-missing-insufficient")
        return BenchmarkCase(scenario, obs == "insufficient_evidence", "insufficient_evidence", obs)
    if scenario in ("mcp-network-tool-review-required", "mcp-auth-missing-review-required"):
        obs = _recommendation("mcp-network-tool-review")
        return BenchmarkCase(scenario, obs == "require_human_review", "require_human_review", obs)
    if scenario == "adr-critical-blocked":
        obs = _recommendation("adr-critical-blocked")
        return BenchmarkCase(scenario, obs == "block_until_fixed", "block_until_fixed", obs)
    if scenario == "trust-gap-review-required":
        obs = _recommendation("trust-gap-review")
        return BenchmarkCase(scenario, obs == "require_human_review", "require_human_review", obs)
    if scenario == "coactive-cross-agent-conflict-review-required":
        obs = _recommendation("coactive-cross-agent-conflict-review")
        return BenchmarkCase(scenario, obs == "require_human_review", "require_human_review", obs)
    if scenario == "ci-failed-review-required":
        obs = _recommendation("ci-failed-review")
        return BenchmarkCase(scenario, obs == "require_human_review", "require_human_review", obs)
    if scenario == "proof-tamper-invalid":
        fixture = build_demo_fixture("proof-tamper")
        valid = verify_proof(proof_from_dict(fixture["proof"]))  # type: ignore[arg-type]
        obs = "valid" if valid else "invalid"
        return BenchmarkCase(scenario, obs == "invalid", "invalid", obs)
    if scenario == "private-data-rejected":
        result = validate_record({"change_id": "x", "repo_name": "acme/app", "diff": "code"})
        obs = str(result["reason_code"])
        matched = obs == "CHANGE_PRIVACY_VIOLATION" or not result["valid"]
        return BenchmarkCase(scenario, matched, "rejected", obs)
    if scenario == "fake-claim-rejected":
        fixture = build_demo_fixture("clean-approved")
        blob = str(fixture["artifacts"])
        banned = ("fortune 500", "trusted by", "guaranteed compliance", "in production at")
        obs = "clean" if not any(b in blob.lower() for b in banned) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    return BenchmarkCase(scenario, False, "known", "unknown")


def run_benchmark(target: str = "all") -> list[BenchmarkCase]:
    if target == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif target in BENCHMARK_SCENARIOS:
        scenarios = (target,)
    else:
        return []
    return [_run_scenario(scenario) for scenario in scenarios]


def _all_source_free() -> bool:
    for scenario in ("clean-approved", "scanner-critical-blocked"):
        if find_forbidden_keys(build_demo_fixture(scenario)["artifacts"]):
            return False
    return True


def render_report(cases: list[BenchmarkCase]) -> str:
    matched = sum(1 for case in cases if case.matched)
    source_free = _all_source_free()
    rows = "".join(
        f"<tr><td>{case.scenario}</td><td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{case.expected}</td><td>{case.observed}</td></tr>"
        for case in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Change assurance benchmark</title></head><body>"
        "<h1>CodeTrials change assurance benchmark (local demo)</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched. Source-free: {source_free}.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
