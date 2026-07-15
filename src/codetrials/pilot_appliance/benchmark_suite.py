"""Deterministic v4.0 assessment benchmark suite (Phase 21).

Each scenario asserts a specific, source-free outcome of the pilot/assessment workflow. Results are
honestly labeled local/demo. Public artifacts exclude forbidden data; no live network calls.
"""

from __future__ import annotations

import html
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys
from codetrials.pilot_appliance.connect import build_connection_plan
from codetrials.pilot_appliance.findings import collect_findings
from codetrials.pilot_appliance.privacy import (
    assert_pilot_public_artifact,
    check_public_artifact_tree,
)
from codetrials.pilot_appliance.proof import build_bundle, build_proof, verify_proof
from codetrials.pilot_appliance.reports import build_report, render_markdown
from codetrials.pilot_appliance.run import run_assessment
from codetrials.pilot_appliance.security_review import write_package
from codetrials.pilot_appliance.success import build_renewal_proposal, build_success_metrics

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "minimal-assessment-success",
    "full-assessment-success",
    "missing-required-connector-blocked",
    "optional-connector-warning",
    "critical-findings-reviewed",
    "no-findings-report-generated",
    "proof-tamper-invalid",
    "security-review-package-source-free",
    "success-summary-no-fake-roi",
    "renewal-proposal-source-free",
    "frontend-assessment-source-free",
    "private-data-rejected",
    "fake-claim-rejected",
)

_SAMPLE_FINDINGS: list[dict[str, object]] = [
    {"source_system_category": "exposure", "finding_category": "critical_exposure_path",
     "severity_bucket": "critical", "proof_status_bucket": "valid"},
    {"source_system_category": "change", "finding_category": "proof_failure",
     "severity_bucket": "critical", "proof_status_bucket": "invalid"},
]


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    expected: str
    observed: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched,
                "expected": self.expected, "observed": self.observed}


def _seed_all_modules(root: Path) -> None:
    for area in ("live", "change", "mcp-trust", "identity", "exposure", "control-tower",
                 "evidence-router"):
        latest = root / ".codetrials" / area / "latest"
        latest.mkdir(parents=True, exist_ok=True)
        (latest / f"{area}-proof.json").write_text(
            '{"proof_status": "valid", "proof_signature": "x"}', encoding="utf-8")


def _run_scenario(scenario: str) -> BenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-assessment-bench-") as tmp:
        root = Path(tmp)
        if scenario == "minimal-assessment-success":
            _seed_all_modules(root)
            run = run_assessment(root)
            obs = str(run["state"])
            return BenchmarkCase(scenario, obs == "assessment_complete", "assessment_complete", obs)
        if scenario == "full-assessment-success":
            _seed_all_modules(root)
            run = run_assessment(root)
            obs = str(run["modules_ran"])
            return BenchmarkCase(scenario, obs == str(run["module_count"]), "all_modules", obs)
        if scenario == "missing-required-connector-blocked":
            plan = build_connection_plan(root)
            obs = str(plan["state"])
            return BenchmarkCase(scenario, obs == "assessment_blocked", "assessment_blocked", obs)
        if scenario == "optional-connector-warning":
            for area in ("live", "identity", "control-tower"):
                latest = root / ".codetrials" / area / "latest"
                latest.mkdir(parents=True, exist_ok=True)
                (latest / "proof.json").write_text(
                    '{"proof_status": "valid", "proof_signature": "x"}', encoding="utf-8")
            plan = build_connection_plan(root)
            obs = "yes" if int(str(plan["optional_missing_count"])) > 0 else "no"
            return BenchmarkCase(scenario, obs == "yes", "yes", obs)
        if scenario == "critical-findings-reviewed":
            findings = collect_findings(root, extra=list(_SAMPLE_FINDINGS))
            obs = str(findings["top_priority_bucket"])
            return BenchmarkCase(scenario, obs == "critical", "critical", obs)
        if scenario == "no-findings-report-generated":
            report = build_report(findings=collect_findings(root))
            codes = report["reason_codes"]
            obs = str(cast("list[object]", codes)[0]) if isinstance(codes, list) and codes else "x"
            return BenchmarkCase(scenario, obs == "ASSESSMENT_REPORT_READY",
                                 "ASSESSMENT_REPORT_READY", obs)
        if scenario == "proof-tamper-invalid":
            bundle = build_bundle({
                "assessment-run.json": {"assessment_run_hash": "r"},
                "assessment-findings.json": {"findings_hash": "f"}})
            proof = build_proof(bundle)
            proof["proof_signature"] = "0" * 64
            obs = "invalid" if not verify_proof(proof) else "valid"
            return BenchmarkCase(scenario, obs == "invalid", "invalid", obs)
        if scenario == "security-review-package-source-free":
            out = root / "pkg"
            write_package(out)
            obs = check_public_artifact_tree(out).status
            return BenchmarkCase(scenario, obs == "passed", "passed", obs)
        if scenario == "success-summary-no-fake-roi":
            metrics = build_success_metrics(
                findings=collect_findings(root, extra=list(_SAMPLE_FINDINGS)),
                proof={"proof_status": "assessment_proof_valid"})
            obs = "clean" if not find_forbidden_keys(metrics) else "leak"
            return BenchmarkCase(scenario, obs == "clean", "clean", obs)
        if scenario == "renewal-proposal-source-free":
            metrics = build_success_metrics(
                findings=collect_findings(root, extra=list(_SAMPLE_FINDINGS)))
            proposal = build_renewal_proposal(metrics)
            try:
                assert_pilot_public_artifact(proposal, source="renewal.md")
                obs = "clean"
            except ValueError:
                obs = "leak"
            return BenchmarkCase(scenario, obs == "clean", "clean", obs)
        if scenario == "frontend-assessment-source-free":
            findings = collect_findings(root, extra=list(_SAMPLE_FINDINGS))
            md = render_markdown(build_report(findings=findings))
            obs = "clean" if "http://" not in md and "https://" not in md else "leak"
            return BenchmarkCase(scenario, obs == "clean", "clean", obs)
        if scenario == "private-data-rejected":
            try:
                assert_pilot_public_artifact({"webhook_url": "https://hooks.slack.com/x"},
                                             source="bench")
                obs = "accepted"
            except ValueError:
                obs = "rejected"
            return BenchmarkCase(scenario, obs == "rejected", "rejected", obs)
        if scenario == "fake-claim-rejected":
            try:
                assert_pilot_public_artifact({"note": "guaranteed ROI of 300%"}, source="bench")
                obs = "accepted"
            except ValueError:
                obs = "rejected"
            return BenchmarkCase(scenario, obs == "rejected", "rejected", obs)
    return BenchmarkCase(scenario, False, "known", "unknown")


def run_benchmark(selection: str = "all") -> list[BenchmarkCase]:
    scenarios = BENCHMARK_SCENARIOS if selection == "all" else (
        (selection,) if selection in BENCHMARK_SCENARIOS else ())
    return [_run_scenario(scenario) for scenario in scenarios]


def render_report(cases: list[BenchmarkCase], *, fmt: str = "html") -> str:
    matched = sum(1 for c in cases if c.matched)
    if fmt == "markdown":
        lines = [
            "# CodeTrials v4.0 assessment benchmark",
            "",
            f"matched {matched}/{len(cases)} scenarios (local_demo, deterministic, no live calls)",
            "",
            "| Scenario | Matched | Expected | Observed |",
            "| --- | --- | --- | --- |",
        ]
        lines.extend(
            f"| {c.scenario} | {c.matched} | {c.expected} | {c.observed} |" for c in cases)
        return "\n".join(lines) + "\n"
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.scenario)}</td><td>{c.matched}</td>"
        f"<td>{html.escape(c.expected)}</td><td>{html.escape(c.observed)}</td>"
        "</tr>"
        for c in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.0 assessment benchmark</title></head><body>"
        "<h1>CodeTrials v4.0 assessment benchmark</h1>"
        f"<p>matched {matched}/{len(cases)} scenarios · local_demo · no live calls</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Matched</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
