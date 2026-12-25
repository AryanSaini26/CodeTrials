"""v4.4.1 founder-led outreach messaging.

Generates source-free, editable outreach assets.  It never sends messages and never fabricates
personalization, pipeline, or customer evidence.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.commercial.privacy import assert_commercial_public_asset


def vendor_outreach() -> dict[str, object]:
    """Return vendor outreach messaging around enterprise deal friction."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "persona": "agent_vendor",
        "positioning": (
            "When an enterprise deal stalls on agent-security evidence, CodeTrials gives the "
            "vendor portable, independently verifiable, source-free assurance for one protected "
            "workflow."
        ),
        "message": (
            "Hi [name],\n\n"
            "I am speaking with AI-agent vendors whose enterprise deployments slow down when "
            "security teams ask for independent evidence that the agent should access GitHub, MCP, "
            "or CI. CodeTrials packages one narrow proof: a source-free Assurance Passport plus "
            "continuous assurance signals for a protected action. Would a twenty-minute problem "
            "discussion be useful if this has blocked a real deployment?"
        ),
        "proof_points": [
            "source-free architecture",
            "portable Passport",
            "continuous assurance",
            "one narrow paid pilot",
        ],
        "do_not_lead_with": ["every technical capability", "module count", "generic platform"],
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="vendor-outreach.json")
    return payload


def enterprise_outreach() -> dict[str, object]:
    """Return enterprise outreach messaging around third-party agent trust."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "persona": "enterprise_security",
        "positioning": (
            "CodeTrials lets the enterprise independently verify an external AI agent and keep "
            "local policy control over MCP, GitHub, or CI protected actions."
        ),
        "message": (
            "Hi [name],\n\n"
            "If your team is evaluating third-party coding or developer agents, I am testing a "
            "source-free way to verify whether an agent remains trustworthy enough for one "
            "protected GitHub, MCP, or CI action. The enterprise keeps local policy control and "
            "can revoke access after posture changes. Would a twenty-minute sandbox-evaluation "
            "discussion be useful?"
        ),
        "proof_points": [
            "independent verification",
            "local policy control",
            "protected MCP/GitHub/CI actions",
            "revocation after posture changes",
            "sandbox evaluation",
        ],
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="enterprise-outreach.json")
    return payload


def partner_outreach() -> dict[str, object]:
    """Return partner outreach messaging for consultancies and integrators."""

    payload: dict[str, object] = {
        "schema_version": "4.4.1",
        "persona": "channel_partner",
        "positioning": (
            "CodeTrials is a technical assurance layer a partner can bring into AI-agent security, "
            "DevSecOps, identity, MCP, or cloud-security engagements."
        ),
        "message": (
            "Hi [name],\n\n"
            "I am looking for partners who help clients approve or govern AI coding agents. "
            "CodeTrials can provide a source-free assurance layer for one protected agent action: "
            "Passport verification, local enterprise policy, continuous trust signals, and "
            "auditable revocation evidence. Would it be worth comparing this to the agent-security "
            "questions you hear from clients?"
        ),
        "target_partners": [
            "AI security consultancies",
            "DevSecOps consultancies",
            "identity specialists",
            "MCP implementation partners",
            "cloud security integrators",
        ],
        "label": "local_demo",
    }
    assert_commercial_public_asset(payload, source="partner-outreach.json")
    return payload


def five_touch_sequence() -> dict[str, object]:
    """Return the five-touch founder-led sequence."""

    sequence: dict[str, object] = {
        "schema_version": "4.4.1",
        "touches": [
            {
                "index": 1,
                "theme": "relevant_observation",
                "guidance": (
                    "Name a public category-level observation and ask one short problem question."
                ),
            },
            {
                "index": 2,
                "theme": "technical_evidence_example",
                "guidance": (
                    "Share the sample evidence package and ask whether this matches their blocker."
                ),
            },
            {
                "index": 3,
                "theme": "narrow_pilot_use_case",
                "guidance": "Offer one vendor, one enterprise, one agent, one protected workflow.",
            },
            {
                "index": 4,
                "theme": "security_or_standards_insight",
                "guidance": (
                    "Reference public-key verification, local policy, or MCP/GitHub control."
                ),
            },
            {
                "index": 5,
                "theme": "close_the_loop",
                "guidance": (
                    "Close politely and ask if agent-trust evidence is not a current priority."
                ),
            },
        ],
        "human_execution_target": {
            "personalized_messages_per_weekday": 10,
            "warm_intro_requests_per_week": 5,
            "public_technical_posts_per_week": 2,
        },
        "automation_boundary": (
            "CodeTrials generates templates only; Aryan sends messages manually."
        ),
        "label": "local_demo",
    }
    assert_commercial_public_asset(sequence, source="five-touch-sequence.json")
    return sequence


def outreach_execution_checklist() -> dict[str, object]:
    """Return the human-only outreach execution checklist."""

    checklist: dict[str, object] = {
        "schema_version": "4.4.1",
        "human_only": True,
        "items": [
            "personalize every message from real research",
            "send ten highly personalized messages per weekday",
            "request five warm introductions per week",
            "publish two public technical posts per week",
            "record every real outcome in private data",
            "do not imply employer sponsorship",
            "do not fabricate pipeline, calls, revenue, or customer interest",
        ],
        "private_storage": ".codetrials/commercial/private/",
        "label": "local_demo",
    }
    assert_commercial_public_asset(checklist, source="outreach-execution-checklist.json")
    return checklist


def phase6_summary() -> dict[str, object]:
    """Return a source-free Phase 6 implementation summary."""

    summary: dict[str, object] = {
        "schema_version": "4.4.1",
        "phase": "founder_led_messaging_and_outreach",
        "code_tickets": ["030", "031", "032", "033"],
        "human_tickets": ["034"],
        "assets": [
            "vendor outreach",
            "enterprise outreach",
            "partner outreach",
            "five-touch sequence",
            "human execution checklist",
        ],
        "human_outreach_not_sent_by_code": True,
        "label": "local_demo",
    }
    assert_commercial_public_asset(summary, source="phase6-summary.json")
    return summary


def write_outreach_pack(out_dir: Path) -> Path:
    """Write founder-led outreach assets."""

    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, object] = {
        "vendor-outreach.json": vendor_outreach(),
        "enterprise-outreach.json": enterprise_outreach(),
        "partner-outreach.json": partner_outreach(),
        "five-touch-sequence.json": five_touch_sequence(),
        "outreach-execution-checklist.json": outreach_execution_checklist(),
        "phase6-summary.json": phase6_summary(),
    }
    for name, payload in artifacts.items():
        _write_json(out_dir / name, payload)
    return out_dir


def _write_json(path: Path, payload: object) -> None:
    assert_commercial_public_asset(payload, source=path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
