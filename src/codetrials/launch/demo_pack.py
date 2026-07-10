"""Polished CodeTrials Launch Kit demo pack generator."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.launch.assessment import write_executive_summary
from codetrials.launch.case_study import write_case_study_draft
from codetrials.launch.demo_script import write_demo_script
from codetrials.launch.intake import LaunchIntake, create_intake, write_intake
from codetrials.launch.mutual_action_plan import write_map
from codetrials.launch.outreach import write_email, write_linkedin
from codetrials.launch.proposal import write_proposal
from codetrials.launch.qualification import score_intake, write_qualification_score
from codetrials.launch.report import LAUNCH_REPORT_ARTIFACTS, LaunchReport
from codetrials.launch.scope import write_scope
from codetrials.launch.security_review import build_security_review_package
from codetrials.launch.success_criteria import write_success_criteria

DEMO_PACK_SCENARIOS: tuple[str, ...] = ("ai-coding-agent-security-assessment",)
DEMO_PACK_FILES: tuple[str, ...] = (
    "README.md",
    "01-intake.json",
    "02-qualification-score.json",
    "03-pilot-scope.md",
    "04-mutual-action-plan.md",
    "05-success-criteria.json",
    "06-assessment/manifest.json",
    "07-executive-summary.md",
    "08-security-review-package/README.md",
    "09-proposal.md",
    "10-outreach/appsec-email.md",
    "10-outreach/platform-linkedin.md",
    "11-pilot-summary.md",
    "12-case-study-draft.md",
    "13-launch-report.html",
    "demo-script-3min.md",
    "demo-script-10min.md",
    "screenshot-checklist.md",
)


class LaunchDemoPackError(ValueError):
    """Raised when a Launch demo pack cannot be generated."""


@dataclass(frozen=True, slots=True)
class DemoAssessmentSection:
    """Source-free assessment section used by the demo package."""

    name: str
    status: str
    artifacts: tuple[dict[str, object], ...]
    warnings: tuple[str, ...]


def generate_demo_pack(
    scenario: str = "ai-coding-agent-security-assessment",
    out_dir: Path = Path("launch-demo"),
) -> Path:
    """Generate a complete source-free Launch Kit demo package."""

    if scenario not in DEMO_PACK_SCENARIOS:
        raise LaunchDemoPackError(f"unknown launch demo-pack scenario: {scenario}")
    out_dir.mkdir(parents=True, exist_ok=True)

    intake = _qualified_intake()
    write_intake(out_dir / "01-intake.json", intake)
    write_qualification_score(
        out_dir / "02-qualification-score.json",
        score_intake(intake),
    )
    write_scope(out_dir / "03-pilot-scope.md", "github-mcp-ci")
    write_map(
        out_dir / "04-mutual-action-plan.md",
        profile="14-day",
        scope_path=out_dir / "03-pilot-scope.md",
    )
    write_success_criteria(out_dir / "05-success-criteria.json", "github-mcp-ci")
    _write_assessment(out_dir / "06-assessment")
    write_executive_summary(out_dir / "06-assessment", out_dir / "07-executive-summary.md")
    build_security_review_package(out_dir / "08-security-review-package")
    write_proposal(out_dir / "09-proposal.md", "design-partner")
    write_email(out_dir / "10-outreach" / "appsec-email.md", "appsec")
    write_linkedin(out_dir / "10-outreach" / "platform-linkedin.md", "platform_lead")
    _write_pilot_summary(out_dir / "11-pilot-summary.md")
    write_case_study_draft(
        out_dir / "11-pilot-summary.md",
        out_dir / "12-case-study-draft.md",
        "local_demo",
    )
    _write_launch_report(out_dir / "13-launch-report.html")
    write_demo_script(out_dir / "demo-script-3min.md", "3min")
    write_demo_script(out_dir / "demo-script-10min.md", "10min")
    (out_dir / "screenshot-checklist.md").write_text(_screenshot_checklist(), encoding="utf-8")
    (out_dir / "README.md").write_text(_readme(scenario), encoding="utf-8")
    return out_dir


def demo_pack_files() -> tuple[str, ...]:
    """Return expected demo-pack files."""

    return DEMO_PACK_FILES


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
            "success_goal": "Assess AI coding agent security posture for appsec buyers.",
        }
    )


def _write_assessment(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    sections = tuple(
        DemoAssessmentSection(
            name=name,
            status="present",
            artifacts=(
                {
                    "path": f"local_demo/{index:02d}-{name.replace(' ', '-')}.json",
                    "sha256": f"demo-hash-{index:02d}",
                    "size_bytes": 256 + index,
                    "private_pattern_types": (),
                },
            ),
            warnings=(),
        )
        for index, name in enumerate(
            (
                "console report",
                "sensor report",
                "ADR report",
                "Trust Center report",
                "pilot/security review package",
                "proof verification summary",
                "privacy summary",
                "risk findings summary",
                "governance gaps summary",
                "remediation summary",
                "limitations",
            ),
            start=1,
        )
    )
    manifest = {
        "source_root": "local_demo",
        "output_dir": "06-assessment",
        "sections": [asdict(section) for section in sections],
        "warnings": [],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (out / "assessment-package.md").write_text(_assessment_markdown(sections), encoding="utf-8")
    for filename, title in (
        ("privacy-summary.md", "Privacy Summary"),
        ("proof-verification-summary.md", "Proof Verification Summary"),
        ("risk-findings-summary.md", "Risk Findings Summary"),
        ("governance-gaps-summary.md", "Governance Gaps Summary"),
        ("remediation-summary.md", "Remediation Summary"),
        ("limitations.md", "Limitations"),
    ):
        (out / filename).write_text(
            f"# {title}\n\nLocal_demo source-free assessment metadata is present.\n",
            encoding="utf-8",
        )


def _assessment_markdown(sections: tuple[DemoAssessmentSection, ...]) -> str:
    lines = [
        "# CodeTrials Launch Assessment Package",
        "",
        "Label: local_demo. This package contains source-free metadata only.",
        "",
    ]
    lines.extend(f"- {section.name}: {section.status}" for section in sections)
    return "\n".join(lines).rstrip() + "\n"


def _write_pilot_summary(out: Path) -> None:
    out.write_text(
        "\n".join(
            (
                "# CodeTrials Launch Pilot Summary",
                "",
                "Label: local_demo. This summary is source-free and uses synthetic demo evidence.",
                "",
                "- Evidence strength: `strong`",
                "- Evidence categories with artifacts: 11/11",
                "- Package warnings: 0",
                "",
                "## what_was_connected",
                "",
                "GitHub, MCP, CI, Console, Sensor, ADR, Trust Center, and proof categories.",
                "",
                "## what_was_observed",
                "",
                "AI coding-agent security posture can be summarized using source-free buckets.",
                "",
                "## what_was_detected",
                "",
                "Risk, governance, privacy, and remediation categories are visible.",
                "",
                "## what_was_validated",
                "",
                "All demo evidence categories are present in local_demo artifacts.",
                "",
                "## what_evidence_was_generated",
                "",
                "Assessment package, security review package, proposal, outreach, and report.",
                "",
                "## what_gaps_remain",
                "",
                "A real buyer would still review scope, legal constraints, and integration access.",
                "",
                "## recommended_next_steps",
                "",
                "Run a design-partner review or a paid assessment using buyer-approved data.",
                "",
                "## paid_pilot_recommendation",
                "",
                "Reasonable to discuss a paid assessment if the buyer confirms the scope.",
                "",
                "## limitations",
                "",
                "This is local_demo evidence, not a customer approval or production outcome.",
            )
        )
        + "\n",
        encoding="utf-8",
    )


def _write_launch_report(out: Path) -> None:
    report = LaunchReport(
        artifact_root_exists=True,
        statuses=tuple((section, "present") for section, _ in LAUNCH_REPORT_ARTIFACTS),
    )
    out.write_text(report.html(), encoding="utf-8")


def _screenshot_checklist() -> str:
    return (
        "# Screenshot checklist\n\n"
        "- `/app/launch` overview showing source-free artifact readiness.\n"
        "- `/app/launch/intake` showing intake status only.\n"
        "- `/app/launch/assessment` showing assessment artifact category status.\n"
        "- `/app/launch/proposal` showing proposal readiness.\n"
        "- `/app/launch/readiness` showing aggregate readiness.\n"
        "\n"
        "Do not capture names, emails, repo identifiers, URLs, logs, prompts, diffs, or secrets.\n"
    )


def _readme(scenario: str) -> str:
    return (
        "# CodeTrials Launch Kit demo pack\n\n"
        f"Scenario: `{scenario}`.\n\n"
        "Label: **local_demo**. This pack demonstrates an AI Coding Agent Security Assessment "
        "workflow using synthetic, source-free data only.\n\n"
        "No customers, revenue, production usage, compliance certification, audit approval, "
        "source code, prompts, raw logs, diffs, repo identifiers, URLs, emails, or secrets are "
        "included.\n\n"
        "## Demo flow\n\n"
        "1. Review the intake and qualification score.\n"
        "2. Walk through pilot scope, mutual action plan, and success criteria.\n"
        "3. Show the assessment and security review packages.\n"
        "4. Review proposal and outreach drafts.\n"
        "5. Finish with pilot summary, case-study draft, launch report, and screenshots.\n"
    )
