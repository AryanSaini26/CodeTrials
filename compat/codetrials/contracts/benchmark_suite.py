"""Deterministic Assurance Contract benchmark suite (Trial 052).

Each scenario asserts a specific, source-free outcome of the contract pipeline. Results are honestly
labeled local/demo. Public artifacts exclude forbidden data; no live network calls.
"""

from __future__ import annotations

import html
import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.contracts import accountability, proof, renewal
from codetrials.contracts.common import find_forbidden_keys, sign_canonical
from codetrials.contracts.compiler import diff_contracts
from codetrials.contracts.privacy import assert_contract_public_artifact
from codetrials.contracts.profiles import build_contract
from codetrials.contracts.run import run_contract
from codetrials.contracts.schema import validate_contract
from codetrials.contracts.trend import build_trend

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "all-objectives-met",
    "one-high-severity-breach",
    "evidence-missing",
    "proof-tampered",
    "active-exception",
    "expired-exception",
    "remediation-overdue",
    "contract-scope-changed",
    "improvement-over-baseline",
    "degradation-after-healthy",
    "assessment-to-contract-conversion",
    "renewal-ready-contract",
    "renewal-not-ready",
    "expansion-opportunity",
    "privacy-rejection",
    "unsupported-evidence-version",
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


def _seed(root: Path, area: str, *, valid: bool = True, risk: str = "low") -> None:
    latest = root / ".codetrials" / area / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    body = {"proof_status": "valid" if valid else "invalid", "overall_risk_bucket": risk}
    signed = {**body, "proof_signature": sign_canonical(body)} if valid else body
    (latest / f"{area}-proof.json").write_text(json.dumps(signed), encoding="utf-8")


def _seed_github(root: Path, **kw: object) -> None:
    for area in ("identity", "change", "live", "control-tower"):
        latest = root / ".codetrials" / area / "latest"
        latest.mkdir(parents=True, exist_ok=True)
        valid = bool(kw.get("valid", True))
        risk = str(kw.get("risk", "low"))
        body = {"proof_status": "valid" if valid else "invalid", "overall_risk_bucket": risk}
        signed = {**body, "proof_signature": sign_canonical(body)} if valid else body
        (latest / f"{area}-proof.json").write_text(json.dumps(signed), encoding="utf-8")


def _first_code(payload: dict[str, object]) -> str:
    codes = payload.get("reason_codes", [])
    if isinstance(codes, list) and codes:
        return str(cast("list[object]", codes)[0])
    return "none"


def _run_scenario(scenario: str) -> BenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-contract-bench-") as tmp:
        root = Path(tmp)
        contract = build_contract("github-only")
        if scenario == "all-objectives-met":
            _seed_github(root, risk="low")
            obs = str(run_contract(root, contract)["contract_status"])
            return BenchmarkCase(scenario, obs == "healthy", "healthy", obs)
        if scenario == "one-high-severity-breach":
            _seed_github(root, risk="critical")
            obs = str(run_contract(root, contract)["contract_status"])
            return BenchmarkCase(scenario, obs == "breached", "breached", obs)
        if scenario == "evidence-missing":
            obs = str(run_contract(root, contract)["contract_status"])
            return BenchmarkCase(scenario, obs == "insufficient_evidence",
                                 "insufficient_evidence", obs)
        if scenario == "proof-tampered":
            _seed_github(root, risk="low")
            signed = proof.build_proof(proof.build_manifest(run=run_contract(root, contract)))
            signed["proof_signature"] = "0" * 64
            obs = "invalid" if not proof.verify_proof(signed) else "valid"
            return BenchmarkCase(scenario, obs == "invalid", "invalid", obs)
        if scenario == "active-exception":
            exc = accountability.build_exception(objective_category="mcp_trust",
                                                 expiry_date="2027-01-01")
            state = accountability.expire_exceptions({"exceptions": [exc]}, as_of_date="2026-09-01")
            return BenchmarkCase(scenario, int(str(state["active_count"])) == 1, "1",
                                 str(state["active_count"]))
        if scenario == "expired-exception":
            exc = accountability.build_exception(objective_category="mcp_trust",
                                                 expiry_date="2026-08-01")
            state = accountability.expire_exceptions({"exceptions": [exc]}, as_of_date="2026-12-01")
            return BenchmarkCase(scenario, int(str(state["expired_count"])) == 1, "1",
                                 str(state["expired_count"]))
        if scenario == "remediation-overdue":
            status = accountability.remediation_status(
                {"commitments": [{"status": "overdue"}]})
            obs = _first_code(status)
            return BenchmarkCase(scenario, obs == "CONTRACT_REMEDIATION_OVERDUE",
                                 "CONTRACT_REMEDIATION_OVERDUE", obs)
        if scenario == "contract-scope-changed":
            diff = diff_contracts(build_contract("github-only"), build_contract("github-mcp-ci"))
            obs = _first_code(diff)
            return BenchmarkCase(scenario, obs == "CONTRACT_SCOPE_CHANGED",
                                 "CONTRACT_SCOPE_CHANGED", obs)
        if scenario == "improvement-over-baseline":
            trend = build_trend({"entries": [
                {"contract_status": "breached", "insufficient_evidence_count": 0},
                {"contract_status": "healthy", "insufficient_evidence_count": 0}]})
            obs = str(trend["direction"])
            return BenchmarkCase(scenario, obs == "improved", "improved", obs)
        if scenario == "degradation-after-healthy":
            trend = build_trend({"entries": [
                {"contract_status": "healthy", "insufficient_evidence_count": 0},
                {"contract_status": "breached", "insufficient_evidence_count": 0}]})
            obs = str(trend["direction"])
            return BenchmarkCase(scenario, obs == "degraded", "degraded", obs)
        if scenario == "assessment-to-contract-conversion":
            from codetrials.contracts.conversion import contract_from_assessment

            _seed(root, "control-tower")
            _seed(root, "identity")
            converted = contract_from_assessment(root, profile="github-only")
            obs = "valid" if validate_contract(converted)["valid"] else "invalid"
            return BenchmarkCase(scenario, obs == "valid", "valid", obs)
        if scenario == "renewal-ready-contract":
            result = renewal.evaluate_renewal(
                run={"contract_status": "healthy", "breached_count": 0,
                     "insufficient_evidence_count": 0},
                proof={"proof_status": "valid"}, run_count=4)
            obs = str(result["renewal_state"])
            return BenchmarkCase(scenario, obs == "strong_candidate", "strong_candidate", obs)
        if scenario == "renewal-not-ready":
            result = renewal.evaluate_renewal(
                run={"contract_status": "breached", "breached_count": 2},
                proof={"proof_status": "invalid"})
            obs = str(result["renewal_state"])
            return BenchmarkCase(scenario, obs == "insufficient_evidence",
                                 "insufficient_evidence", obs)
        if scenario == "expansion-opportunity":
            result = renewal.evaluate_renewal(
                run={"contract_status": "healthy", "breached_count": 0},
                proof={"proof_status": "valid"}, run_count=4,
                contract={"scope": {"surfaces": ["github"]}})
            obs = "yes" if result["expansion_options"] else "no"
            return BenchmarkCase(scenario, obs == "yes", "yes", obs)
        if scenario == "privacy-rejection":
            try:
                assert_contract_public_artifact({"repo_name": "org/private"}, source="bench")
                obs = "accepted"
            except ValueError:
                obs = "rejected"
            return BenchmarkCase(scenario, obs == "rejected", "rejected", obs)
        if scenario == "unsupported-evidence-version":
            obs = "invalid" if not validate_contract({"version": "9.9"})["valid"] else "valid"
            return BenchmarkCase(scenario, obs == "invalid", "invalid", obs)
    return BenchmarkCase(scenario, False, "known", "unknown")


def run_benchmark(selection: str = "all") -> list[BenchmarkCase]:
    scenarios = BENCHMARK_SCENARIOS if selection == "all" else (
        (selection,) if selection in BENCHMARK_SCENARIOS else ())
    cases = [_run_scenario(scenario) for scenario in scenarios]
    for case in cases:
        assert not find_forbidden_keys(case.to_dict())
    return cases


def render_report(cases: list[BenchmarkCase], *, fmt: str = "html") -> str:
    matched = sum(1 for c in cases if c.matched)
    if fmt == "markdown":
        lines = [
            "# CodeTrials v4.1 assurance benchmark",
            "",
            f"matched {matched}/{len(cases)} scenarios (local_demo, deterministic, no live calls)",
            "",
            "| Scenario | Matched | Expected | Observed |",
            "| --- | --- | --- | --- |",
        ]
        lines.extend(f"| {c.scenario} | {c.matched} | {c.expected} | {c.observed} |" for c in cases)
        return "\n".join(lines) + "\n"
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.scenario)}</td><td>{c.matched}</td>"
        f"<td>{html.escape(c.expected)}</td><td>{html.escape(c.observed)}</td>"
        "</tr>"
        for c in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.1 assurance benchmark</title></head><body>"
        "<h1>CodeTrials v4.1 assurance benchmark</h1>"
        f"<p>matched {matched}/{len(cases)} scenarios · local_demo · no live calls</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Matched</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
