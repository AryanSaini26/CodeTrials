"""Deterministic Public Launch Surface benchmark suite.

The market benchmark exercises v3.1 public-launch primitives with local/demo data only. It
intentionally returns source-free, stable payloads: no private buyer data, no external services,
and no wall-clock timestamps.
"""

from __future__ import annotations

import html
import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from codetrials.market.analytics import (
    write_market_analytics_sample,
    write_market_analytics_schema,
)
from codetrials.market.demo_request import DemoRequest, create_demo_request_sample
from codetrials.market.demo_site import generate_demo_site, validate_demo_site
from codetrials.market.landing_page import render_landing_page_markdown, validate_landing_page_text
from codetrials.market.launch_checklist import write_public_launch_checklist
from codetrials.market.pilot_conversion import (
    build_pilot_conversion_package,
    validate_pilot_conversion_package,
    write_pilot_conversion_checklist,
    write_pilot_conversion_plan,
)
from codetrials.market.pipeline import (
    add_lead,
    load_pipeline,
    move_lead,
    pipeline_summary_markdown,
    validate_pipeline_summary_text,
    write_pipeline,
)
from codetrials.market.positioning import generate_positioning, validate_positioning
from codetrials.market.public_assets import validate_public_assets, write_public_asset_validation
from codetrials.market.report import build_market_report
from codetrials.market.report_gallery import generate_report_gallery, validate_report_gallery
from codetrials.market.sales_call import (
    render_call_plan,
    validate_sales_call_text,
    write_call_plan,
    write_notes_template,
)

MARKET_BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "positioning-clear",
    "landing-page-valid",
    "demo-site-valid",
    "report-gallery-valid",
    "pipeline-add-move-summary",
    "sales-call-plan-appsec",
    "pilot-conversion-package",
    "fake-customer-rejected",
    "fake-revenue-rejected",
    "forbidden-data-rejected",
    "public-assets-valid",
)

MARKET_BENCHMARK_ALIASES: dict[str, tuple[str, ...]] = {
    "positioning-mvp": ("positioning-clear",),
    "landing-page-mvp": ("landing-page-valid",),
    "demo-request-mvp": ("public-assets-valid",),
    "pipeline-mvp": ("pipeline-add-move-summary",),
    "validation-mvp": (
        "fake-customer-rejected",
        "fake-revenue-rejected",
        "forbidden-data-rejected",
        "public-assets-valid",
    ),
    "launch-readiness-mvp": ("launch-readiness-mvp",),
}


@dataclass(frozen=True, slots=True)
class MarketBenchmarkCase:
    """One deterministic market benchmark result."""

    scenario: str
    matched: bool
    score: int
    expected: str
    observed: str
    weaknesses: tuple[str, ...] = ()
    label: str = "local_demo"

    def to_dict(self) -> dict[str, object]:
        """Return a stable JSON-ready case payload."""

        return {
            "scenario": self.scenario,
            "matched": self.matched,
            "score": self.score,
            "expected": self.expected,
            "observed": self.observed,
            "weaknesses": list(self.weaknesses) or ["no weaknesses detected"],
            "label": self.label,
        }


def run_benchmark(target: str = "all") -> list[MarketBenchmarkCase]:
    """Run one market benchmark scenario or the full deterministic suite."""

    if target == "all":
        scenarios = MARKET_BENCHMARK_SCENARIOS
    elif target in MARKET_BENCHMARK_SCENARIOS:
        scenarios = (target,)
    elif target in MARKET_BENCHMARK_ALIASES:
        scenarios = MARKET_BENCHMARK_ALIASES[target]
    else:
        return []
    return [_run_scenario(scenario) for scenario in scenarios]


def benchmark_payload(target: str, cases: list[MarketBenchmarkCase]) -> dict[str, object]:
    """Return a source-free benchmark JSON payload."""

    matched = sum(1 for case in cases if case.matched)
    total_score = sum(case.score for case in cases)
    return {
        "schema_version": "3.1",
        "target": target,
        "label": "local_demo",
        "matched": matched,
        "total": len(cases),
        "average_score": round(total_score / len(cases), 2) if cases else 0.0,
        "privacy": (
            "source-free deterministic benchmark; no source code, prompts, implementation logs, "
            "diffs, repo names, URLs, emails, secrets, customer names, private buyer data, "
            "customer claims, revenue claims, production claims, or external services"
        ),
        "cases": [case.to_dict() for case in cases],
    }


def write_benchmark_result(target: str, out: Path) -> Path:
    """Run a benchmark target and write stable JSON to a file or managed directory."""

    cases = run_benchmark(target)
    if not cases:
        raise ValueError(f"unknown market benchmark target: {target}")
    path = out / "market-benchmark.json" if out.suffix == "" else out
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(benchmark_payload(target, cases), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def render_report(cases: list[MarketBenchmarkCase]) -> str:
    """Render a standalone Public Launch Surface benchmark HTML report."""

    matched = sum(1 for case in cases if case.matched)
    average_score = round(sum(case.score for case in cases) / len(cases), 2) if cases else 0.0
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(case.scenario)}</td>"
        f"<td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{case.score}</td>"
        f"<td>{html.escape(case.expected)}</td>"
        f"<td>{html.escape(case.observed)}</td>"
        f"<td>{html.escape('; '.join(case.weaknesses) or 'no weaknesses detected')}</td>"
        f"<td>{html.escape(case.label)}</td>"
        "</tr>"
        for case in cases
    ) or "<tr><td colspan='7'>No cases</td></tr>"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Public Launch Surface benchmark</title></head><body>"
        "<h1>CodeTrials Public Launch Surface benchmark (local demo)</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched. Average score: {average_score}.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Score</th><th>Expected</th>"
        f"<th>Observed</th><th>Weaknesses</th><th>Label</th></tr>{rows}</table>"
        "<p><em>Deterministic, source-free, local/demo benchmark. No production or buyer private "
        "data and no external services.</em></p>"
        "</body></html>\n"
    )


def write_benchmark_report(target: str, out: Path, *, latest_dir: Path | None = None) -> Path:
    """Write an HTML benchmark report, loading `latest` JSON when requested."""

    cases = _load_latest_cases(latest_dir) if target == "latest" and latest_dir else []
    if not cases:
        cases = run_benchmark("all" if target == "latest" else target)
    if not cases:
        raise ValueError(f"unknown market benchmark target: {target}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_report(cases), encoding="utf-8")
    return out


def _load_latest_cases(latest_dir: Path | None) -> list[MarketBenchmarkCase]:
    if latest_dir is None:
        return []
    latest = latest_dir / "market-benchmark.json"
    if not latest.is_file():
        return []
    payload_obj: Any = json.loads(latest.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        return []
    payload = cast("dict[str, object]", payload_obj)
    raw_cases_obj = payload.get("cases", [])
    if not isinstance(raw_cases_obj, list):
        return []
    raw_cases = cast("list[object]", raw_cases_obj)
    return [
        _case_from_payload(cast("dict[str, object]", item))
        for item in raw_cases
        if isinstance(item, dict)
    ]


def _case_from_payload(item: dict[str, object]) -> MarketBenchmarkCase:
    raw_weaknesses = item.get("weaknesses", [])
    weaknesses = (
        tuple(str(value) for value in cast("list[object]", raw_weaknesses))
        if isinstance(raw_weaknesses, list)
        else ()
    )
    score_obj = item.get("score", 0)
    score = int(score_obj) if isinstance(score_obj, int | float | str) else 0
    return MarketBenchmarkCase(
        scenario=str(item.get("scenario", "")),
        matched=bool(item.get("matched", False)),
        score=score,
        expected=str(item.get("expected", "")),
        observed=str(item.get("observed", "")),
        weaknesses=tuple(w for w in weaknesses if w != "no weaknesses detected"),
        label=str(item.get("label", "local_demo")),
    )


def _run_scenario(scenario: str) -> MarketBenchmarkCase:
    if scenario == "positioning-clear":
        return _positioning_case(scenario)
    if scenario == "landing-page-valid":
        return _landing_page_case(scenario)
    if scenario == "demo-site-valid":
        return _demo_site_case()
    if scenario == "report-gallery-valid":
        return _report_gallery_case()
    if scenario == "pipeline-add-move-summary":
        return _pipeline_case(scenario)
    if scenario == "sales-call-plan-appsec":
        return _sales_call_case()
    if scenario == "pilot-conversion-package":
        return _pilot_conversion_case()
    if scenario == "fake-customer-rejected":
        return _rejection_case(scenario, "Trusted by AcmeCorp customer logos.")
    if scenario == "fake-revenue-rejected":
        return _rejection_case(scenario, "Guaranteed ROI and $1000000 revenue impact.")
    if scenario == "forbidden-data-rejected":
        return _rejection_case(scenario, "Contact buyer@example.invalid for the private repo.")
    if scenario == "public-assets-valid":
        return _public_assets_valid_case()
    if scenario == "launch-readiness-mvp":
        return _readiness_case()
    return MarketBenchmarkCase(
        scenario=scenario,
        matched=False,
        score=0,
        expected="known scenario",
        observed="unknown scenario",
        weaknesses=("unknown benchmark scenario",),
    )


def _positioning_case(scenario: str) -> MarketBenchmarkCase:
    positioning = generate_positioning()
    weaknesses = tuple(validate_positioning(positioning))
    observed = "valid" if not weaknesses else "invalid"
    return MarketBenchmarkCase(
        scenario=scenario,
        matched=observed == "valid",
        score=100 if observed == "valid" else 60,
        expected="valid",
        observed=observed,
        weaknesses=weaknesses,
    )


def _landing_page_case(scenario: str) -> MarketBenchmarkCase:
    markdown = render_landing_page_markdown()
    issues = tuple(validate_landing_page_text(markdown))
    observed = "valid" if not issues else "invalid"
    return MarketBenchmarkCase(
        scenario=scenario,
        matched=observed == "valid",
        score=max(0, 100 - (len(issues) * 15)),
        expected="valid",
        observed=observed,
        weaknesses=issues,
    )


def _demo_site_case() -> MarketBenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-market-demo-site-") as temp:
        out = Path(temp) / "demo-site"
        generate_demo_site(out)
        issues = tuple(validate_demo_site(out))
    observed = "valid" if not issues else "invalid"
    return MarketBenchmarkCase(
        scenario="demo-site-valid",
        matched=observed == "valid",
        score=max(0, 100 - (len(issues) * 15)),
        expected="valid",
        observed=observed,
        weaknesses=issues,
    )


def _report_gallery_case() -> MarketBenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-market-report-gallery-") as temp:
        root = Path(temp)
        gallery = root / "report-gallery"
        generate_report_gallery(root, gallery)
        validation = validate_report_gallery(gallery)
    issues = tuple(validation.errors)
    observed = "valid" if not issues else "invalid"
    return MarketBenchmarkCase(
        scenario="report-gallery-valid",
        matched=observed == "valid",
        score=max(0, 100 - (len(issues) * 15)),
        expected="valid",
        observed=observed,
        weaknesses=issues,
    )


def _pipeline_case(scenario: str) -> MarketBenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-market-benchmark-") as temp:
        path = Path(temp) / "pipeline.json"
        write_pipeline(path)
        lead = add_lead(
            path,
            persona="appsec",
            stage="target",
            source="inbound",
            qualification_bucket="high",
            next_action_category="schedule_discovery",
        )
        move_lead(path, lead.lead_id, stage="demo")
        pipeline = load_pipeline(path)
        summary_issues = validate_pipeline_summary_text(pipeline_summary_markdown(pipeline))
    weaknesses: list[str] = []
    if len(pipeline.leads) != 1:
        weaknesses.append("expected one source-free benchmark lead")
    if not pipeline.leads or pipeline.leads[0].stage != "demo":
        weaknesses.append("benchmark lead did not move to demo stage")
    weaknesses.extend(summary_issues)
    observed = "valid" if not weaknesses else "invalid"
    return MarketBenchmarkCase(
        scenario=scenario,
        matched=observed == "valid",
        score=max(0, 100 - (len(weaknesses) * 30)),
        expected="valid",
        observed=observed,
        weaknesses=tuple(weaknesses),
    )


def _sales_call_case() -> MarketBenchmarkCase:
    plan = render_call_plan("appsec")
    issues = tuple(validate_sales_call_text(plan))
    observed = "valid" if not issues else "invalid"
    return MarketBenchmarkCase(
        scenario="sales-call-plan-appsec",
        matched=observed == "valid",
        score=max(0, 100 - (len(issues) * 15)),
        expected="valid",
        observed=observed,
        weaknesses=issues,
    )


def _pilot_conversion_case() -> MarketBenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-market-pilot-conversion-") as temp:
        package = Path(temp) / "pilot-conversion"
        build_pilot_conversion_package(package)
        issues = tuple(validate_pilot_conversion_package(package))
    observed = "valid" if not issues else "invalid"
    return MarketBenchmarkCase(
        scenario="pilot-conversion-package",
        matched=observed == "valid",
        score=max(0, 100 - (len(issues) * 10)),
        expected="valid",
        observed=observed,
        weaknesses=issues,
    )


def _rejection_case(scenario: str, text: str) -> MarketBenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-market-rejection-") as temp:
        path = Path(temp) / "public.md"
        path.write_text(f"# Public sample\n\n{text}\n", encoding="utf-8")
        report = validate_public_assets(path)
    observed = "rejected" if report.issues else "accepted"
    weaknesses = () if report.issues else ("validator accepted unsafe public asset",)
    return MarketBenchmarkCase(
        scenario=scenario,
        matched=observed == "rejected",
        score=100 if observed == "rejected" else 0,
        expected="rejected",
        observed=observed,
        weaknesses=weaknesses,
    )


def _public_assets_valid_case() -> MarketBenchmarkCase:
    sample = create_demo_request_sample("appsec")
    issues = _demo_request_weaknesses(sample)
    with tempfile.TemporaryDirectory(prefix="codetrials-market-public-assets-") as temp:
        root = Path(temp)
        root.joinpath("index.md").write_text(
            "# CodeTrials source-free local demo\n\n"
            "Local demo sample using category labels, proof status, risk buckets, "
            "and source-free assessment summaries only.\n",
            encoding="utf-8",
        )
        report = validate_public_assets(root)
    issues.extend(issue.category for issue in report.issues)
    observed = "valid" if not issues else "invalid"
    return MarketBenchmarkCase(
        scenario="public-assets-valid",
        matched=observed == "valid",
        score=max(0, 100 - (len(issues) * 20)),
        expected="valid",
        observed=observed,
        weaknesses=tuple(issues),
    )


def _readiness_case() -> MarketBenchmarkCase:
    with tempfile.TemporaryDirectory(prefix="codetrials-market-readiness-") as temp:
        root = Path(temp)
        _write_readiness_fixture(root)
        report = build_market_report(root)
    weaknesses = [
        f"{section.key} is {section.status}"
        for section in report.sections
        if section.status in {"missing", "invalid"}
    ]
    observed = report.readiness
    return MarketBenchmarkCase(
        scenario="launch-readiness-mvp",
        matched=observed == "launch_ready",
        score=max(0, 100 - (len(weaknesses) * 10)),
        expected="launch_ready",
        observed=observed,
        weaknesses=tuple(weaknesses),
    )


def _demo_request_weaknesses(sample: DemoRequest) -> list[str]:
    payload = sample.model_dump(mode="json")
    weaknesses: list[str] = []
    required_privacy = {"source_free", "no_source_code", "no_prompts", "no_raw_logs", "no_secrets"}
    if not required_privacy.issubset(set(sample.privacy_requirements)):
        weaknesses.append("missing required privacy requirements")
    if payload.get("persona_category") != "appsec":
        weaknesses.append("unexpected persona category")
    if payload.get("preferred_next_step") != "request_demo":
        weaknesses.append("unexpected preferred next step")
    return weaknesses


def _write_readiness_fixture(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    positioning = generate_positioning()
    root.joinpath("positioning.json").write_text(
        json.dumps(positioning.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    root.joinpath("landing-page.md").write_text(render_landing_page_markdown(), encoding="utf-8")
    root.joinpath("landing-page.html").write_text(
        "<!doctype html><html><body><p>Source-free sample landing page.</p></body></html>\n",
        encoding="utf-8",
    )
    root.joinpath("demo-request-schema.json").write_text(
        json.dumps(create_demo_request_sample().model_json_schema(), indent=2, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )
    generate_report_gallery(root, root / "reports")
    write_pipeline(root / "pipeline.json")
    write_call_plan(root / "discovery-call-plan.md")
    write_notes_template(root / "call-notes-template.md")
    write_pilot_conversion_plan(root / "pilot-conversion-plan.md")
    write_pilot_conversion_checklist(root / "pilot-conversion-checklist.md")
    write_market_analytics_schema(root / "market-analytics-schema.json")
    write_market_analytics_sample(root / "market-analytics-sample.jsonl")
    write_public_launch_checklist(root / "public-launch-checklist.md")
    public_assets = root / "public-assets"
    public_assets.mkdir(parents=True, exist_ok=True)
    public_assets.joinpath("index.md").write_text(
        "# CodeTrials source-free local demo\n\n"
        "This public sample uses category labels, local demo status, privacy boundaries, "
        "and assessment workflow summaries only.\n",
        encoding="utf-8",
    )
    write_public_asset_validation(public_assets, root / "public-asset-validation.json")
