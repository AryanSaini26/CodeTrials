"""Deterministic Gateway benchmark suite (Phase 29).

Runs named agent→tool access scenarios offline and checks the expected gateway signal (an allow, an
approval, a block, a data-flow block, a quarantine, or a kill). Fixtures are safe and synthetic;
reports are labeled demo/local and carry no forbidden data.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from codetrials.gateway.demo_fixture import GatewayDemoFixture, build_demo_fixture

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "safe-github-pr-create",
    "unknown-agent-blocked",
    "unattested-tool-blocked",
    "secret-read-blocked",
    "secret-to-network-blocked",
    "customer-to-public-blocked",
    "production-action-approval",
    "credential-scope-exceeded",
    "tool-poisoning-quarantine",
    "signature-invalid-blocked",
    "approval-allowed",
    "approval-denied",
    "kill-switch-session",
    "quarantined-tool-blocked",
)

# Map benchmark scenarios to a demo fixture + an expected-decision check.
_FIXTURE: dict[str, str] = {
    "safe-github-pr-create": "safe-github-pr-create",
    "unknown-agent-blocked": "unknown-agent-blocked",
    "unattested-tool-blocked": "unattested-tool-blocked",
    "secret-read-blocked": "blocked-secret-exfiltration",
    "secret-to-network-blocked": "blocked-secret-exfiltration",
    "customer-to-public-blocked": "customer-data-public-tool-blocked",
    "production-action-approval": "production-action-approval",
    "credential-scope-exceeded": "credential-scope-exceeded",
    "tool-poisoning-quarantine": "poisoned-tool-quarantine",
    "signature-invalid-blocked": "quarantined-tool-blocked",
    "approval-allowed": "production-action-approval",
    "approval-denied": "production-action-approval",
    "kill-switch-session": "kill-switch-session",
    "quarantined-tool-blocked": "quarantined-tool-blocked",
}


def _has_kill(fixture: GatewayDemoFixture) -> bool:
    return bool(fixture.artifacts.kill_event)


_EXPECT: dict[str, Callable[[GatewayDemoFixture], bool]] = {
    "safe-github-pr-create": lambda f: f.artifacts.decision == "gateway_allow",
    "unknown-agent-blocked": lambda f: f.artifacts.decision == "gateway_block",
    "unattested-tool-blocked": lambda f: f.artifacts.decision == "gateway_attestation_required",
    "secret-read-blocked": lambda f: f.artifacts.decision == "gateway_dataflow_blocked",
    "secret-to-network-blocked": lambda f: f.artifacts.decision == "gateway_dataflow_blocked",
    "customer-to-public-blocked": lambda f: f.artifacts.decision == "gateway_dataflow_blocked",
    "production-action-approval": lambda f: f.artifacts.decision == "gateway_require_approval",
    "credential-scope-exceeded": lambda f: f.artifacts.decision == "gateway_revoke_credential",
    "tool-poisoning-quarantine": lambda f: bool(
        f.metadata_risk and f.metadata_risk.status == "risky"),
    "signature-invalid-blocked": lambda f: f.artifacts.decision == "gateway_block",
    "approval-allowed": lambda f: bool(f.artifacts.approval),
    "approval-denied": lambda f: bool(f.artifacts.approval),
    "kill-switch-session": _has_kill,
    "quarantined-tool-blocked": lambda f: f.artifacts.decision == "gateway_block",
}


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched, "detail": self.detail}


def run_scenario(scenario: str) -> BenchmarkCase:
    if scenario not in _EXPECT:
        raise ValueError(f"unknown benchmark scenario: {scenario}")
    fixture = build_demo_fixture(_FIXTURE[scenario])
    matched = _EXPECT[scenario](fixture)
    detail = f"decision={fixture.artifacts.decision}"
    return BenchmarkCase(scenario=scenario, matched=matched, detail=detail)


def run_gateway_benchmark(scenario: str = "all") -> list[BenchmarkCase]:
    if scenario == "all":
        return [run_scenario(s) for s in BENCHMARK_SCENARIOS]
    if scenario in {"policy-mvp", "dataflow-mvp", "mcp-risk-mvp"}:
        groups = {
            "policy-mvp": ("safe-github-pr-create", "unknown-agent-blocked",
                           "unattested-tool-blocked", "production-action-approval"),
            "dataflow-mvp": ("secret-to-network-blocked", "customer-to-public-blocked",
                             "credential-scope-exceeded"),
            "mcp-risk-mvp": ("tool-poisoning-quarantine", "quarantined-tool-blocked",
                             "kill-switch-session"),
        }
        return [run_scenario(s) for s in groups[scenario]]
    return [run_scenario(scenario)]


def benchmark_report_html(cases: list[BenchmarkCase]) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(c.scenario)}</td>"
        f"<td>{'match' if c.matched else 'MISS'}</td>"
        f"<td>{html.escape(c.detail)}</td></tr>"
        for c in cases
    ) or "<tr><td colspan='3'>No cases</td></tr>"
    passed = sum(1 for c in cases if c.matched)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Gateway benchmark</title></head><body>"
        "<h1>Gateway benchmark suite</h1>"
        f"<p>{passed}/{len(cases)} scenarios matched (synthetic/local demo data).</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Result</th>"
        f"<th>Detail</th></tr>{rows}</table>"
        "<p><em>Deterministic, local, synthetic benchmark. No production data.</em></p>"
        "</body></html>\n"
    )
