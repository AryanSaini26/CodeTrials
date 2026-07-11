"""Polished Public Launch Surface demo-pack generator."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.market.demo_request import demo_request_schema
from codetrials.market.demo_site import generate_demo_site
from codetrials.market.docs_entry import render_docs_entry
from codetrials.market.landing_page import write_landing_page
from codetrials.market.launch_checklist import write_public_launch_checklist
from codetrials.market.pilot_conversion import write_pilot_conversion_plan
from codetrials.market.pipeline import add_lead, write_pipeline
from codetrials.market.positioning import generate_positioning, positioning_to_markdown
from codetrials.market.public_assets import write_public_asset_validation
from codetrials.market.report import write_market_report
from codetrials.market.report_gallery import generate_report_gallery
from codetrials.market.sales_call import write_call_plan

MARKET_DEMO_PACK_FILES: tuple[str, ...] = (
    "README.md",
    "positioning.md",
    "landing-page.md",
    "landing-page.html",
    "demo-site/index.html",
    "report-gallery/index.html",
    "docs-start-here.md",
    "demo-request-schema.json",
    "pipeline-sample.json",
    "discovery-call-plan.md",
    "pilot-conversion-plan.md",
    "public-launch-checklist.md",
    "public-asset-validation.json",
    "market-report.html",
    "screenshot-checklist.md",
)

MARKET_DEMO_PACK_SCENARIOS: tuple[str, ...] = ("ai-coding-agent-security-assessment",)


class MarketDemoPackError(ValueError):
    """Raised when a Public Launch Surface demo pack cannot be generated."""


def generate_market_demo_pack(
    out_dir: Path = Path("market-demo"),
    *,
    scenario: str = "ai-coding-agent-security-assessment",
) -> Path:
    """Generate a complete source-free Public Launch Surface demo package."""

    if scenario not in MARKET_DEMO_PACK_SCENARIOS:
        raise MarketDemoPackError(f"unknown market demo-pack scenario: {scenario}")
    out_dir.mkdir(parents=True, exist_ok=True)

    positioning = generate_positioning()
    (out_dir / "positioning.md").write_text(positioning_to_markdown(positioning), encoding="utf-8")
    write_landing_page(out_dir / "landing-page.md", format_name="markdown")
    write_landing_page(out_dir / "landing-page.html", format_name="html")
    generate_demo_site(out_dir / "demo-site")
    generate_report_gallery(out_dir, out_dir / "report-gallery")
    generate_report_gallery(out_dir, out_dir / "reports")
    (out_dir / "docs-start-here.md").write_text(render_docs_entry(), encoding="utf-8")
    _write_demo_request_schema(out_dir / "demo-request-schema.json")
    _write_pipeline_sample(out_dir / "pipeline-sample.json")
    write_call_plan(out_dir / "discovery-call-plan.md")
    write_pilot_conversion_plan(out_dir / "pilot-conversion-plan.md")
    write_public_launch_checklist(out_dir / "public-launch-checklist.md")
    (out_dir / "screenshot-checklist.md").write_text(_screenshot_checklist(), encoding="utf-8")
    (out_dir / "README.md").write_text(_readme(scenario), encoding="utf-8")
    validation = write_public_asset_validation(
        _write_public_validation_subset(out_dir),
        out_dir / "public-asset-validation.json",
    )
    if validation.issues:
        issues = ", ".join(f"{issue.relative_path}:{issue.category}" for issue in validation.issues)
        raise MarketDemoPackError(f"generated market demo pack failed validation: {issues}")
    write_market_report(out_dir / "market-report.html", out_dir, "html")
    return out_dir


def market_demo_pack_files() -> tuple[str, ...]:
    """Return expected demo-pack files."""

    return MARKET_DEMO_PACK_FILES


def _write_demo_request_schema(path: Path) -> None:
    schema = demo_request_schema()
    schema["$id"] = "codetrials_local_schema_market_demo_request"
    path.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_pipeline_sample(path: Path) -> None:
    write_pipeline(path)
    add_lead(
        path,
        persona="appsec",
        stage="discovery",
        source="warm_intro",
        qualification_bucket="high",
        next_action_category="schedule_discovery",
        artifact_links=["reports/index.html", "demo-site/index.html"],
    )


def _write_public_validation_subset(out_dir: Path) -> Path:
    subset = out_dir / "public-validation"
    subset.mkdir(parents=True, exist_ok=True)
    subset.joinpath("index.md").write_text(
        "# CodeTrials source-free local demo\n\n"
        "Label: local_demo / sample.\n\n"
        "This public validation subset summarizes the demo pack using category labels, "
        "risk buckets, proof status, and assessment workflow summaries only.\n",
        encoding="utf-8",
    )
    return subset


def _readme(scenario: str) -> str:
    return (
        "# CodeTrials Public Launch Surface demo pack\n\n"
        f"Scenario: **{scenario}**. Label: local_demo / sample.\n\n"
        "This package shows how an AppSec, platform, AI governance, or startup CTO buyer can "
        "understand the AI Coding Agent Security Assessment, review source-free proof examples, "
        "request a demo, and move into a founder-led discovery and pilot workflow.\n\n"
        "It is local demo material only. It does not claim customers, revenue, production "
        "adoption, compliance certification, testimonials, or logo claims. It excludes source "
        "code, prompts, implementation logs, diffs, repository identifiers, private names, emails, "
        "URLs, and secrets.\n\n"
        "Suggested flow:\n\n"
        "1. Open `landing-page.html`.\n"
        "2. Open `demo-site/index.html`.\n"
        "3. Open `report-gallery/index.html`.\n"
        "4. Review `demo-request-schema.json` and `pipeline-sample.json`.\n"
        "5. Use `discovery-call-plan.md` and `pilot-conversion-plan.md`.\n"
        "6. Check `public-asset-validation.json` and `market-report.html`.\n"
    )


def _screenshot_checklist() -> str:
    return (
        "# Public Launch Surface screenshot checklist\n\n"
        "Label: local_demo / sample.\n\n"
        "- [ ] Landing-page hero and privacy model\n"
        "- [ ] Demo-site overview page\n"
        "- [ ] Demo-site telemetry/proof page\n"
        "- [ ] Sample report gallery index\n"
        "- [ ] Demo-request schema fields\n"
        "- [ ] Founder-led pipeline sample\n"
        "- [ ] Discovery-call plan\n"
        "- [ ] Pilot-conversion plan\n"
        "- [ ] Public launch checklist\n"
        "- [ ] Public asset validation result\n"
        "- [ ] Market readiness report\n"
    )
