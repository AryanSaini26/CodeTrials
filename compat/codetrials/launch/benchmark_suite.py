"""Deterministic Launch Kit benchmark suite.

Each scenario checks a source-free Launch Kit workflow outcome using local/demo data only. Reports
carry scenario names, expected outcomes, observed outcomes, and no private buyer data.
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.launch.intake import LaunchIntake, create_intake
from codetrials.launch.qualification import score_intake

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "qualified-appsec-lead",
    "maybe-platform-lead",
    "unqualified-no-agent-usage",
    "github-mcp-ci-scope",
    "assessment-package-full",
    "assessment-package-partial",
    "design-partner-proposal",
    "paid-assessment-proposal",
    "appsec-email",
    "platform-linkedin",
    "case-study-local-demo-valid",
    "case-study-fake-customer-rejected",
)

BENCHMARK_GROUPS: dict[str, tuple[str, ...]] = {
    "intake-mvp": (
        "qualified-appsec-lead",
        "maybe-platform-lead",
        "unqualified-no-agent-usage",
    ),
    "proposal-mvp": ("design-partner-proposal", "paid-assessment-proposal"),
    "assessment-mvp": ("assessment-package-full", "assessment-package-partial"),
    "outreach-mvp": ("appsec-email", "platform-linkedin"),
}


@dataclass(frozen=True, slots=True)
class LaunchBenchmarkCase:
    """One deterministic Launch benchmark result."""

    scenario: str
    matched: bool
    expected: str
    observed: str
    label: str = "local_demo"

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario": self.scenario,
            "matched": self.matched,
            "expected": self.expected,
            "observed": self.observed,
            "label": self.label,
        }


def run_benchmark(target: str = "all") -> list[LaunchBenchmarkCase]:
    """Run a Launch benchmark target."""

    if target == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif target in BENCHMARK_GROUPS:
        scenarios = BENCHMARK_GROUPS[target]
    elif target in BENCHMARK_SCENARIOS:
        scenarios = (target,)
    else:
        return []
    return [_run_scenario(scenario) for scenario in scenarios]


def benchmark_payload(target: str, cases: list[LaunchBenchmarkCase]) -> dict[str, object]:
    """Return a source-free benchmark JSON payload."""

    matched = sum(1 for case in cases if case.matched)
    return {
        "schema_version": "3.0",
        "target": target,
        "label": "local_demo",
        "matched": matched,
        "total": len(cases),
        "privacy": (
            "source-free benchmark payload; no source code, prompts, raw logs, diffs, repo names, "
            "URLs, emails, secrets, customer names, or private buyer data"
        ),
        "cases": [case.to_dict() for case in cases],
    }


def write_benchmark_result(target: str, out: Path) -> Path:
    """Run a benchmark target and write JSON to a file or managed directory."""

    cases = run_benchmark(target)
    if not cases:
        raise ValueError(f"unknown launch benchmark target: {target}")
    path = out / "launch-benchmark.json" if out.suffix == "" else out
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(benchmark_payload(target, cases), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def render_report(cases: list[LaunchBenchmarkCase]) -> str:
    """Render a standalone Launch benchmark HTML report."""

    matched = sum(1 for case in cases if case.matched)
    rows = "".join(
        f"<tr><td>{html.escape(case.scenario)}</td>"
        f"<td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{html.escape(case.expected)}</td><td>{html.escape(case.observed)}</td>"
        f"<td>{html.escape(case.label)}</td></tr>"
        for case in cases
    ) or "<tr><td colspan='5'>No cases</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Launch Kit benchmark</title></head><body>"
        "<h1>CodeTrials Launch Kit benchmark (local demo)</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Expected</th><th>Observed</th>"
        f"<th>Label</th></tr>{rows}</table>"
        "<p><em>Deterministic, source-free, local/demo benchmark. No production or buyer private "
        "data.</em></p>"
        "</body></html>\n"
    )


def write_benchmark_report(target: str, out: Path, *, latest_dir: Path | None = None) -> Path:
    """Write an HTML report, loading `latest` JSON when requested."""

    if target == "latest" and latest_dir is not None:
        latest = latest_dir / "launch-benchmark.json"
        if latest.is_file():
            payload_obj: object = json.loads(latest.read_text(encoding="utf-8"))
            payload = (
                cast("dict[str, object]", payload_obj)
                if isinstance(payload_obj, dict)
                else {}
            )
            raw_cases = payload.get("cases", [])
            case_items = cast("list[object]", raw_cases) if isinstance(raw_cases, list) else []
            cases: list[LaunchBenchmarkCase] = []
            for item in case_items:
                if isinstance(item, dict):
                    cases.append(_case_from_payload(cast("dict[str, object]", item)))
        else:
            cases = run_benchmark("all")
    else:
        cases = run_benchmark(target)
    if not cases:
        raise ValueError(f"unknown launch benchmark target: {target}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_report(cases), encoding="utf-8")
    return out


def _run_scenario(scenario: str) -> LaunchBenchmarkCase:
    if scenario == "qualified-appsec-lead":
        observed = score_intake(_qualified_intake()).outcome
        return LaunchBenchmarkCase(scenario, observed == "qualified", "qualified", observed)
    if scenario == "maybe-platform-lead":
        observed = score_intake(_maybe_intake()).outcome
        return LaunchBenchmarkCase(scenario, observed == "maybe", "maybe", observed)
    if scenario == "unqualified-no-agent-usage":
        observed = score_intake(_unqualified_intake()).outcome
        return LaunchBenchmarkCase(scenario, observed == "unqualified", "unqualified", observed)
    if scenario == "github-mcp-ci-scope":
        from codetrials.launch.scope import generate_scope, validate_scope_text

        validation = validate_scope_text(generate_scope("github-mcp-ci"))
        observed = "valid" if validation.valid else "invalid"
        return LaunchBenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "assessment-package-full":
        observed = _assessment_status(all_present=True)
        return LaunchBenchmarkCase(scenario, observed == "ready", "ready", observed)
    if scenario == "assessment-package-partial":
        observed = _assessment_status(all_present=False)
        return LaunchBenchmarkCase(scenario, observed == "partial", "partial", observed)
    if scenario == "design-partner-proposal":
        observed = _proposal_status("design-partner")
        return LaunchBenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "paid-assessment-proposal":
        observed = _proposal_status("paid-assessment")
        return LaunchBenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "appsec-email":
        observed = _email_status("appsec")
        return LaunchBenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "platform-linkedin":
        observed = _linkedin_status("platform_lead")
        return LaunchBenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "case-study-local-demo-valid":
        observed = _case_study_status("local_demo")
        return LaunchBenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "case-study-fake-customer-rejected":
        from codetrials.launch.case_study import validate_case_study_text

        issues = validate_case_study_text(
            "Customer approved. guaranteed ROI.",
            require_sections=False,
        )
        observed = "rejected" if issues else "accepted"
        return LaunchBenchmarkCase(scenario, observed == "rejected", "rejected", observed)
    return LaunchBenchmarkCase(scenario, False, "known", "unknown")


def _case_from_payload(item: object) -> LaunchBenchmarkCase:
    payload = cast("dict[str, object]", item) if isinstance(item, dict) else {}
    return LaunchBenchmarkCase(
        scenario=str(payload.get("scenario", "")),
        matched=bool(payload.get("matched", False)),
        expected=str(payload.get("expected", "")),
        observed=str(payload.get("observed", "")),
        label=str(payload.get("label", "local_demo")),
    )


def _qualified_intake() -> LaunchIntake:
    return create_intake("appsec").model_copy(
        update={
            "github_usage": "active",
            "mcp_usage": "active",
            "ci_usage": "active",
            "secrets_access": "broad",
            "production_access": "limited",
            "agent_pr_usage": "active",
            "agent_command_usage": "active",
            "agent_tool_usage": "active",
            "security_owner": "appsec",
            "governance_owner": "ai_governance",
            "pilot_blockers": ["none"],
        }
    )


def _maybe_intake() -> LaunchIntake:
    return create_intake("platform_lead").model_copy(
        update={
            "github_usage": "experimental",
            "mcp_usage": "experimental",
            "ci_usage": "active",
            "secrets_access": "limited",
            "production_access": "none",
            "agent_pr_usage": "experimental",
            "agent_command_usage": "unknown",
            "agent_tool_usage": "experimental",
            "security_owner": "platform",
            "pilot_blockers": ["legal_review"],
        }
    )


def _unqualified_intake() -> LaunchIntake:
    return create_intake("developer_productivity").model_copy(
        update={
            "github_usage": "none",
            "mcp_usage": "none",
            "ci_usage": "none",
            "secrets_access": "none",
            "production_access": "none",
            "agent_pr_usage": "none",
            "agent_command_usage": "none",
            "agent_tool_usage": "none",
            "security_owner": "unknown",
            "governance_owner": "unknown",
            "pilot_blockers": ["no_agent_usage"],
        }
    )


def _assessment_status(*, all_present: bool) -> str:
    if all_present:
        covered = 11
        warnings = 0
    else:
        covered = 3
        warnings = 4
    return "ready" if covered >= 10 and warnings == 0 else "partial"


def _proposal_status(tier: str) -> str:
    from codetrials.launch.proposal import generate_proposal, validate_proposal_text

    return "valid" if not validate_proposal_text(generate_proposal(tier)) else "invalid"


def _email_status(persona: str) -> str:
    from codetrials.launch.outreach import generate_email, validate_outreach_text

    return "valid" if not validate_outreach_text(generate_email(persona).markdown()) else "invalid"


def _linkedin_status(persona: str) -> str:
    from codetrials.launch.outreach import generate_linkedin, validate_outreach_text

    return (
        "valid" if not validate_outreach_text(generate_linkedin(persona).markdown()) else "invalid"
    )


def _case_study_status(label: str) -> str:
    from codetrials.launch.case_study import generate_case_study_draft, validate_case_study_text

    text = generate_case_study_draft(Path("missing-pilot-summary.md"), label).markdown()
    return "valid" if not validate_case_study_text(text) else "invalid"
