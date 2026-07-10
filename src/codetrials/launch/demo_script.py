"""Source-free Launch Kit demo script generation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

DemoScriptLength = Literal["3min", "10min", "30min"]

DEMO_SCRIPT_LENGTHS: tuple[DemoScriptLength, ...] = ("3min", "10min", "30min")
DEMO_FLOW: tuple[str, ...] = (
    "problem",
    "setup",
    "source-free telemetry",
    "console sessions",
    "ADR incident",
    "Trust Center",
    "evidence/proof",
    "security assessment offer",
    "next steps",
)

FORBIDDEN_DEMO_CLAIMS: tuple[str, ...] = (
    "customer approved",
    "compliance certified",
    "guaranteed roi",
    "guaranteed revenue",
    "raw source",
    "raw prompts",
    "raw logs",
    "raw diffs",
    "secret value",
)


@dataclass(frozen=True, slots=True)
class DemoScript:
    """A buyer-safe Launch Kit demo script."""

    length: DemoScriptLength
    title: str
    sections: tuple[tuple[str, str], ...]

    def markdown(self) -> str:
        """Render the script as Markdown."""

        parts = [
            f"# {self.title}",
            "",
            (
                "Label: local_demo. Use this script for honest buyer discovery; do not claim "
                "customer approval, revenue, production usage, or compliance certification."
            ),
            "",
            "Demo promise: show how CodeTrials packages existing source-free evidence into an "
            "AI Coding Agent Security Assessment without exposing source code, prompts, logs, "
            "diffs, repository identifiers, URLs, secrets, or customer data.",
            "",
        ]
        for heading, body in self.sections:
            parts.extend((f"## {heading}", "", body.strip(), ""))
        return "\n".join(parts).rstrip() + "\n"


def list_demo_script_lengths() -> tuple[DemoScriptLength, ...]:
    """Return supported demo script lengths."""

    return DEMO_SCRIPT_LENGTHS


def generate_demo_script(length: DemoScriptLength | str) -> DemoScript:
    """Generate a source-free Launch Kit demo script."""

    if length not in DEMO_SCRIPT_LENGTHS:
        supported = ", ".join(DEMO_SCRIPT_LENGTHS)
        raise ValueError(f"unknown demo script length: {length}; supported lengths: {supported}")
    script = DemoScript(
        length=length,
        title=f"CodeTrials Launch Demo Script ({length})",
        sections=_sections_for_length(length),
    )
    issues = validate_demo_script_text(script.markdown())
    if issues:
        raise ValueError(f"demo script contains unsupported claim(s): {', '.join(issues)}")
    return script


def validate_demo_script_text(text: str) -> tuple[str, ...]:
    """Return privacy, compliance, or fake-traction phrases that should not appear."""

    lowered = text.lower()
    issues = [claim for claim in FORBIDDEN_DEMO_CLAIMS if claim in lowered]
    missing = [
        f"missing section: {section}" for section in DEMO_FLOW if f"## {section}" not in text
    ]
    return tuple((*issues, *missing))


def write_demo_script(out: Path, length: DemoScriptLength | str) -> Path:
    """Write one demo script as Markdown."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(generate_demo_script(length).markdown(), encoding="utf-8")
    return out


def _sections_for_length(length: DemoScriptLength | str) -> tuple[tuple[str, str], ...]:
    if length == "3min":
        return _three_minute_sections()
    if length == "10min":
        return _ten_minute_sections()
    if length == "30min":
        return _thirty_minute_sections()
    raise ValueError(f"unknown demo script length: {length}")


def _three_minute_sections() -> tuple[tuple[str, str], ...]:
    return (
        (
            "problem",
            (
                "Open with the buyer pain: AI coding agents now touch code review, MCP tools, CI, "
                "and credentials, but security teams rarely get a source-free way to understand "
                "what happened and what controls worked."
            ),
        ),
        (
            "setup",
            (
                "Show the Launch Kit workspace and say the demo uses local demo artifacts only. "
                "The point is the assessment workflow, not a new installation marathon."
            ),
        ),
        (
            "source-free telemetry",
            (
                "Explain that CodeTrials summarizes categories, risk buckets, hashes, proof "
                "status, and reason codes while excluding source, prompts, logs, diffs, URLs, and "
                "secrets from buyer-facing launch artifacts."
            ),
        ),
        (
            "console sessions",
            (
                "Open the console summary and point to session risk, setup health, evidence "
                "coverage, and recommended next actions. Keep the screen focused on the buyer "
                "question: can we see risky agent behavior without private payloads?"
            ),
        ),
        (
            "ADR incident",
            (
                "Show one incident-style summary: what signal was observed, what response plan "
                "would be reviewed, and what remains a buyer decision."
            ),
        ),
        (
            "Trust Center",
            (
                "Show governance evidence: privacy posture, proof verification, gaps, and "
                "questionnaire-ready answers that are clearly marked as readiness evidence, not "
                "certification."
            ),
        ),
        (
            "evidence/proof",
            (
                "Call out artifact hashes and proof status. The buyer should leave believing the "
                "assessment is inspectable, repeatable, and source-free."
            ),
        ),
        (
            "security assessment offer",
            (
                "Position the offer as an AI Coding Agent Security Assessment: connect relevant "
                "workflows, review source-free telemetry, validate controls, and deliver findings "
                "plus a remediation plan."
            ),
        ),
        (
            "next steps",
            (
                "Ask for a 20-minute follow-up to confirm scope, success criteria, security review "
                "needs, and whether a design-partner or paid-assessment path fits."
            ),
        ),
    )


def _ten_minute_sections() -> tuple[tuple[str, str], ...]:
    return (
        (
            "problem",
            (
                "Frame the operational gap: agent usage is spreading across pull requests, MCP "
                "servers, local commands, and CI, but buyers do not want to send private source or "
                "logs to evaluate the risk. Ask which of those surfaces matters most to them."
            ),
        ),
        (
            "setup",
            (
                "Show the Launch workspace, intake, qualification score, and pilot scope. "
                "Emphasize "
                "that the workflow packages existing CodeTrials evidence into a buyer-ready path: "
                "intake, scope, assessment package, proposal, pilot summary, and next step."
            ),
        ),
        (
            "source-free telemetry",
            (
                "Walk through the privacy promise in plain language. CodeTrials keeps launch "
                "artifacts at the category and evidence level: source system category, agent "
                "category, risk bucket, proof status, reason code, and redacted summary."
            ),
        ),
        (
            "console sessions",
            (
                "Use the console to show high-level session health, risky-session visibility, "
                "evidence coverage, and recommended actions. Avoid opening deep modules unless the "
                "buyer asks; this demo is about whether the assessment answers their operating "
                "questions."
            ),
        ),
        (
            "ADR incident",
            (
                "Show how an incident-style view turns a risky action into a reviewable story: "
                "trigger category, severity bucket, likely response owner, remediation category, "
                "and limitations. Mention that the buyer still owns the final decision."
            ),
        ),
        (
            "Trust Center",
            (
                "Show evidence and gap summaries that help with security review. Be explicit that "
                "these are readiness artifacts and questionnaire support, not certification or "
                "third-party audit approval."
            ),
        ),
        (
            "evidence/proof",
            (
                "Show hashes, proof verification status, and report links. Explain that this makes "
                "the pilot repeatable: the same assessment can be rerun after controls or agent "
                "workflows change."
            ),
        ),
        (
            "security assessment offer",
            (
                "Tie the demo to a narrow paid or design-partner assessment: connect GitHub, MCP, "
                "CI, or local-agent workflows; review findings; validate controls; produce a "
                "security-review package and remediation plan."
            ),
        ),
        (
            "next steps",
            (
                "End by choosing one concrete next step: review security questions, agree on pilot "
                "scope, or schedule a working session to define success criteria and buyer "
                "responsibilities."
            ),
        ),
    )


def _thirty_minute_sections() -> tuple[tuple[str, str], ...]:
    return (
        (
            "problem",
            (
                "Start with discovery. Ask where agents are already used, who owns security "
                "review, "
                "which workflows touch tools or CI, and what would make a pilot worthwhile. Then "
                "state the assessment hypothesis: buyers need evidence of agent behavior and "
                "control effectiveness without exposing private engineering data."
            ),
        ),
        (
            "setup",
            (
                "Show the Launch Kit flow from intake to proposal. Move through generated buyer "
                "intake, qualification bucket, pilot scope, mutual action plan, and success "
                "criteria. Keep the framing commercial and operational: what evidence will be "
                "delivered, who needs to review it, and what decision it supports."
            ),
        ),
        (
            "source-free telemetry",
            (
                "Spend a few minutes on boundaries. Launch artifacts can include persona category, "
                "company-size bucket, source-system category, tool category, risk bucket, maturity "
                "bucket, proof status, reason code, artifact hash, and redacted summary. They do "
                "not include private payloads. Invite the buyer to challenge the boundary."
            ),
        ),
        (
            "console sessions",
            (
                "Open the console and narrate only the assessment-relevant surfaces: setup health, "
                "session risk, evidence coverage, recommended actions, and report links. If asked "
                "about internals, acknowledge the deeper platform, but keep the demo centered on "
                "the buyer workflow."
            ),
        ),
        (
            "ADR incident",
            (
                "Use one incident example to show how a risky agent action becomes a response "
                "conversation. Cover detection category, severity, response owner, recommended "
                "action, remediation category, and what evidence exists. Say plainly when evidence "
                "is missing or only a demo fixture."
            ),
        ),
        (
            "Trust Center",
            (
                "Show the Trust Center-style package: privacy boundaries, proof verification, "
                "gaps, "
                "questionnaire support, and limitations. Make the legal boundary clear: this is "
                "security-review readiness support, not a compliance certification."
            ),
        ),
        (
            "evidence/proof",
            (
                "Walk through proof status, artifact hashes, and an executive summary. Explain how "
                "a buyer could compare before and after control changes, or use the artifacts in a "
                "security review without needing source-level evidence in the launch package."
            ),
        ),
        (
            "security assessment offer",
            (
                "Present the offer: a narrow AI Coding Agent Security Assessment with agreed "
                "systems, privacy boundaries, timeline, buyer responsibilities, CodeTrials "
                "responsibilities, deliverables, remediation summary, and limitations. Do not "
                "promise outcomes; promise a repeatable evidence workflow."
            ),
        ),
        (
            "next steps",
            (
                "Close with a mutual action plan. Pick the buyer owner, security reviewer, pilot "
                "surface, success criteria, and review date. Offer either a design-partner pilot "
                "or "
                "paid assessment, depending on urgency, fit, and procurement readiness."
            ),
        ),
    )
