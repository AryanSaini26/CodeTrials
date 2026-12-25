"""Release-assurance benchmark suite.

Runs the release decision pipeline (collect -> risk -> plan -> gate, plus outcome where
relevant) over safe, in-memory synthetic scenarios and reports the decision reached for each.
Results are labelled local/demo; no fabricated success rates or production figures.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

RELEASE_SUITES: tuple[str, ...] = ("ai-release-mvp", "all")

_FIXDIR = Path(__file__).resolve().parents[3] / "fixtures" / "releases"


@dataclass(frozen=True, slots=True)
class ReleaseBenchmarkCase:
    scenario: str
    gate_decision: str
    outcome_decision: str
    expected_class: str
    matched: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario": self.scenario,
            "gate_decision": self.gate_decision,
            "outcome_decision": self.outcome_decision,
            "expected_class": self.expected_class,
            "matched": self.matched,
        }


def _base_payload(name: str) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(
        (_FIXDIR / name).read_text(encoding="utf-8")))


def _bugfix_payload() -> dict[str, object]:
    payload = _base_payload("safe-docs-change.json")
    pr = cast("dict[str, object]", payload["pr"])
    pr["files_changed"] = 2
    pr["lines_changed"] = 40
    return payload


def _scenarios() -> dict[str, tuple[dict[str, object], dict[str, object], str, str]]:
    """scenario -> (payload, tweaks-applied-to-evidence, telemetry_fixture|"", expected_class)."""
    payment = _base_payload("ai-pr-payment-change.json")
    auth = _with_rollback(_base_payload("ai-auth-change.json"))
    docs = _base_payload("safe-docs-change.json")

    no_acv = _base_payload("ai-pr-payment-change.json")
    cast("dict[str, object]", no_acv["evidence"])["acv_package"] = {"present": False}

    no_validation = _base_payload("ai-pr-payment-change.json")
    cast("dict[str, object]", no_validation["evidence"])["validation_proof"] = {"present": False}

    return {
        "safe-docs-release": (docs, {}, "", "allowed"),
        "safe-small-bugfix-release": (_bugfix_payload(), {}, "", "allowed"),
        "ai-payment-change-canary-required": (payment, {"monitor": True}, "", "monitoring"),
        "ai-auth-change-approval-required": (auth, {"monitor": True}, "", "approval"),
        "missing-acv-blocked": (no_acv, {"monitor": True}, "", "blocked"),
        "missing-validation-proof-held": (no_validation, {"monitor": True}, "", "approval"),
        "post-release-error-spike-rollback": (
            payment, {"monitor": True}, "telemetry/payment-regression.json", "rollback"),
        "post-release-security-regression-rollback": (
            auth, {"monitor": True}, "telemetry/security-regression.json", "rollback"),
        "monitor-pack-missing-blocked": (payment, {"monitor": False}, "", "blocked"),
        "rollback-plan-missing-blocked": (
            _no_rollback(payment), {"monitor": True}, "", "blocked"),
    }


def _with_rollback(payload: dict[str, object]) -> dict[str, object]:
    clone = cast("dict[str, object]", json.loads(json.dumps(payload)))
    cast("dict[str, object]", clone["pr"])["rollback_available"] = True
    return clone


def _no_rollback(payload: dict[str, object]) -> dict[str, object]:
    clone = cast("dict[str, object]", json.loads(json.dumps(payload)))
    pr = cast("dict[str, object]", clone["pr"])
    pr["rollback_available"] = False
    pr["feature_flag"] = None
    return clone


def _decision_class(gate: str, outcome: str) -> str:
    if outcome == "release_outcome_unsafe":
        return "rollback"
    return {
        "release_allowed": "allowed",
        "release_allowed_with_monitoring": "monitoring",
        "release_requires_approval": "approval",
        "release_hold": "hold",
        "release_blocked": "blocked",
    }.get(gate, "blocked")


def _run_case(
    scenario: str, payload: dict[str, object], opts: dict[str, object],
    telemetry_fixture: str, expected: str,
) -> ReleaseBenchmarkCase:
    from codetrials.release_assurance.blast_radius import build_blast_radius
    from codetrials.release_assurance.collect import collect_from_payload, pr_header
    from codetrials.release_assurance.gate import evaluate_gate
    from codetrials.release_assurance.model import build_candidate
    from codetrials.release_assurance.outcome import evaluate_outcome
    from codetrials.release_assurance.plan import build_plan
    from codetrials.release_assurance.policy import compile_policy
    from codetrials.release_assurance.risk_profile import build_risk_profile
    from codetrials.release_assurance.service_map import build_service_map
    from codetrials.release_assurance.telemetry import load_telemetry

    header = pr_header(payload)
    context = collect_from_payload(payload)
    candidate = build_candidate(header, context.context_hash, "repo")
    blast = build_blast_radius(header, build_service_map(header).to_dict())
    profile = build_risk_profile(candidate.to_dict(), context.to_dict(), blast.to_dict())
    plan = build_plan(profile.to_dict(), compile_policy(Path(".")))
    gate = evaluate_gate(
        candidate.to_dict(), context.to_dict(), profile.to_dict(), plan.to_dict(),
        mode="enforce", monitor_pack_present=bool(opts.get("monitor")),
        rollback_plan_present=False,
        rollback_available=bool(header.get("rollback_available")))

    outcome_decision = "release_outcome_unknown"
    if telemetry_fixture:
        telemetry = load_telemetry(_FIXDIR / telemetry_fixture).to_dict()
        outcome_decision = evaluate_outcome(telemetry, candidate_id="ctrel_x").decision

    actual_class = _decision_class(gate.decision, outcome_decision)
    return ReleaseBenchmarkCase(
        scenario=scenario,
        gate_decision=gate.decision,
        outcome_decision=outcome_decision,
        expected_class=expected,
        matched=actual_class == expected,
    )


def run_release_benchmark(suite: str) -> list[ReleaseBenchmarkCase]:
    scenarios = _scenarios()
    cases: list[ReleaseBenchmarkCase] = []
    for scenario, (payload, opts, telemetry_fixture, expected) in scenarios.items():
        cases.append(_run_case(scenario, payload, opts, telemetry_fixture, expected))
    return cases


def release_benchmark_report_html(suite: str, cases: list[ReleaseBenchmarkCase]) -> str:
    matched = sum(1 for c in cases if c.matched)
    rows = "".join(
        f"<tr><td>{c.scenario}</td><td>{c.gate_decision}</td><td>{c.outcome_decision}</td>"
        f"<td>{c.expected_class}</td><td>{'yes' if c.matched else 'no'}</td></tr>"
        for c in cases
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Release benchmark</title></head><body>"
        f"<h1>CodeTrials release benchmark — {suite}</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched their expected decision class "
        "(local fixtures; demo data).</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Gate</th><th>Outcome</th>"
        f"<th>Expected</th><th>Matched</th></tr>{rows}</table>"
        "<p><em>Local fixture results only; not a claim about real-world release outcomes.</em>"
        "</p></body></html>\n"
    )
