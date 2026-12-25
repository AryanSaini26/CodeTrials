"""Buyer persona library for source-free Launch Kit assets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PersonaId = Literal[
    "appsec",
    "platform_lead",
    "developer_productivity",
    "ai_governance",
    "security_engineering_manager",
    "startup_cto",
    "vp_engineering",
    "ciso",
]

PERSONA_ORDER: tuple[PersonaId, ...] = (
    "appsec",
    "platform_lead",
    "developer_productivity",
    "ai_governance",
    "security_engineering_manager",
    "startup_cto",
    "vp_engineering",
    "ciso",
)

PERSONA_ALIASES: dict[str, PersonaId] = {
    "dev_productivity": "developer_productivity",
    "security_manager": "security_engineering_manager",
}


class PersonaProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: PersonaId
    title: str
    pain_points: list[str] = Field(min_length=1)
    likely_objections: list[str] = Field(min_length=1)
    technical_concerns: list[str] = Field(min_length=1)
    privacy_concerns: list[str] = Field(min_length=1)
    preferred_proof_artifacts: list[str] = Field(min_length=1)
    preferred_demo_angle: str
    qualifying_questions: list[str] = Field(min_length=1)

    @field_validator(
        "pain_points",
        "likely_objections",
        "technical_concerns",
        "privacy_concerns",
        "preferred_proof_artifacts",
        "qualifying_questions",
    )
    @classmethod
    def list_values_are_not_blank(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("persona list values must not be blank")
        return value

    @field_validator("title", "preferred_demo_angle")
    @classmethod
    def text_values_are_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("persona text values must not be blank")
        return value


_RAW_PERSONAS: dict[PersonaId, dict[str, object]] = {
    "appsec": {
        "title": "Application Security",
        "pain_points": [
            "AI coding agents change code faster than manual review queues can absorb.",
            "Security findings are hard to connect to exact agent behavior and evidence.",
        ],
        "likely_objections": [
            "We already have SAST and code review.",
            "We cannot upload source, prompts, or logs to another product.",
        ],
        "technical_concerns": [
            "Secret exposure, unsafe dependency changes, and unreviewed security bypasses.",
            "Evidence quality for failed or blocked agent attempts.",
        ],
        "privacy_concerns": [
            "No source code, prompts, raw logs, repo names, customer names, or secrets in exports.",
            "Artifacts must stay local and be redacted before sharing.",
        ],
        "preferred_proof_artifacts": [
            "Source-free executive summary",
            "Policy proof bundle",
            "Redacted diff and finding summary",
            "Runtime gateway decision proof",
        ],
        "preferred_demo_angle": "Show a risky agent change blocked with clean evidence.",
        "qualifying_questions": [
            "Which AI coding agents are currently allowed to modify code?",
            "What kinds of security checks gate agent-created changes today?",
            "Who reviews evidence when an agent fails or is blocked?",
        ],
    },
    "platform_lead": {
        "title": "Platform Engineering Lead",
        "pain_points": [
            "Teams adopt agents unevenly, creating inconsistent controls and support burden.",
            "CI failures from agent changes are hard to triage at scale.",
        ],
        "likely_objections": [
            "We do not want another platform to operate.",
            "Agent workflows differ too much across teams.",
        ],
        "technical_concerns": [
            "Local-first setup, GitHub Actions compatibility, and repeatable worktree isolation.",
            "Whether reports can be generated without changing the main checkout.",
        ],
        "privacy_concerns": [
            "Keep generated evidence source-free and usable by platform stakeholders.",
            "Avoid exposing internal repository topology in demo artifacts.",
        ],
        "preferred_proof_artifacts": [
            "Suite report",
            "Timeline view",
            "Agent comparison",
            "CI workflow example",
        ],
        "preferred_demo_angle": "Compare multiple agents in isolated worktrees with one command.",
        "qualifying_questions": [
            "How many teams run coding agents in CI or local automation?",
            "Where do agent evaluations currently run?",
            "What would make platform rollout safer without slowing teams down?",
        ],
    },
    "developer_productivity": {
        "title": "Developer Productivity",
        "pain_points": [
            "Agent output quality is inconsistent across tasks and attempts.",
            "Developers lose time interpreting flaky checks and unclear agent failures.",
        ],
        "likely_objections": [
            "Extra gates may slow developers down.",
            "A benchmark may not reflect our real work.",
        ],
        "technical_concerns": [
            "Attempt variance, verification instability, and actionable failure summaries.",
            "Fast local demos that finish during a team discussion.",
        ],
        "privacy_concerns": [
            "Share productivity findings without source snippets or private developer context.",
            "Keep logs redacted before persistence.",
        ],
        "preferred_proof_artifacts": [
            "Reliability analysis",
            "Attempt statistics",
            "Score breakdown",
            "Demo suite output",
        ],
        "preferred_demo_angle": "Show best/worst attempts and where agent reliability breaks.",
        "qualifying_questions": [
            "Which agent tasks waste the most developer time today?",
            "How do you measure successful agent adoption?",
            "What checks are too noisy to trust as agent gates?",
        ],
    },
    "ai_governance": {
        "title": "AI Governance",
        "pain_points": [
            "Leadership needs evidence that agent use is controlled and auditable.",
            "Policy expectations are hard to translate into engineering checks.",
        ],
        "likely_objections": [
            "Governance reports often lack engineering detail.",
            "We need policy outputs that are safe to share broadly.",
        ],
        "technical_concerns": [
            "Traceability from run decision to findings, policy, and proof.",
            "Consistent risk labels across reports and dashboards.",
        ],
        "privacy_concerns": [
            "Governance artifacts must be source-free and free of private buyer data.",
            "Shared summaries must avoid prompts, raw logs, and secret values.",
        ],
        "preferred_proof_artifacts": [
            "Trust profile",
            "Policy proof",
            "Launch security review package",
            "Source-free launch report",
        ],
        "preferred_demo_angle": "Turn an unsafe agent run into a governance-ready decision record.",
        "qualifying_questions": [
            "Who owns AI coding-agent policy today?",
            "Which evidence would satisfy governance review?",
            "Do security and platform teams use the same agent risk language?",
        ],
    },
    "security_engineering_manager": {
        "title": "Security Engineering Manager",
        "pain_points": [
            "Security teams need repeatable agent assessments without bespoke consulting work.",
            "Risky agent behavior can hide in noisy diffs and CI output.",
        ],
        "likely_objections": [
            "We cannot allocate a team to a long pilot.",
            "We need findings that map to remediation work.",
        ],
        "technical_concerns": [
            "Forbidden paths, deleted tests, dependency changes, and large-diff scope violations.",
            "Clear blocking decisions and remediation summaries.",
        ],
        "privacy_concerns": [
            "Assessment deliverables should be safe for internal leadership circulation.",
            "Private repository names and raw security logs must stay out of launch artifacts.",
        ],
        "preferred_proof_artifacts": [
            "Risk findings",
            "Remediation summary",
            "Security review package",
            "Evidence manifest",
        ],
        "preferred_demo_angle": "Show a blocked unsafe change and the remediation handoff.",
        "qualifying_questions": [
            "Which security controls should always block agent-created changes?",
            "What evidence do reviewers need to trust an agent assessment?",
            "How quickly would a pilot need to produce a usable security summary?",
        ],
    },
    "startup_cto": {
        "title": "Startup CTO",
        "pain_points": [
            "Small teams want agent speed without surprise security regressions.",
            "They need a practical pilot, not a heavyweight platform migration.",
        ],
        "likely_objections": [
            "We are too early for formal governance.",
            "We need this to be cheap, local, and quick.",
        ],
        "technical_concerns": [
            "Simple local setup, GitHub compatibility, and actionable output.",
            "Whether the demo explains risk without enterprise process overhead.",
        ],
        "privacy_concerns": [
            "Keep investor/customer-sensitive details out of generated artifacts.",
            "Avoid collecting private startup repository metadata.",
        ],
        "preferred_proof_artifacts": [
            "One-page summary",
            "Demo report",
            "Pilot scope",
            "Mutual action plan",
        ],
        "preferred_demo_angle": "Run the local demo and leave with a concrete pilot plan.",
        "qualifying_questions": [
            "Which agent workflow is most business-critical today?",
            "What security failure would be most costly for the team?",
            "Who would sponsor a one-week assessment?",
        ],
    },
    "vp_engineering": {
        "title": "VP Engineering",
        "pain_points": [
            "Agent adoption creates velocity promises but unclear operational risk.",
            "Engineering leaders need a way to compare agents and justify rollout decisions.",
        ],
        "likely_objections": [
            "We need business-level signal, not just technical reports.",
            "Pilot scope must be crisp and low-disruption.",
        ],
        "technical_concerns": [
            "Pass rate, reliability, cost visibility, and rollout readiness.",
            "Evidence that unsafe agents are blocked without slowing safe work.",
        ],
        "privacy_concerns": [
            "Executive artifacts must not leak repository or customer identifiers.",
            "Reports should be shareable outside the core engineering team.",
        ],
        "preferred_proof_artifacts": [
            "Leaderboard",
            "Success criteria",
            "Pilot summary",
            "Executive summary",
        ],
        "preferred_demo_angle": "Show agent ranking and a decision-ready pilot recommendation.",
        "qualifying_questions": [
            "Which team should be the first safe rollout candidate?",
            "What success metric would justify broader agent adoption?",
            "What is the current cost of failed or risky agent work?",
        ],
    },
    "ciso": {
        "title": "CISO",
        "pain_points": [
            "AI coding agents expand change velocity and third-party tool risk.",
            "Security leaders need proof that sensitive data is not exposed in agent workflows.",
        ],
        "likely_objections": [
            "We cannot approve anything that sees source or secrets.",
            "We need evidence suitable for audit and risk committees.",
        ],
        "technical_concerns": [
            "Dataflow blocking, credential scope, quarantine, and policy enforcement evidence.",
            "Critical findings and incident-ready proof artifacts.",
        ],
        "privacy_concerns": [
            "No secrets, prompts, raw logs, source, repo names, customer names, or URLs in "
            "outputs.",
            "Local-first operation and redacted exports by default.",
        ],
        "preferred_proof_artifacts": [
            "Gateway proof",
            "Secret-redaction evidence",
            "Policy decision summary",
            "Security review package",
        ],
        "preferred_demo_angle": (
            "Block a synthetic secret exfiltration attempt with verifiable proof."
        ),
        "qualifying_questions": [
            "Which agent tools can access credentials or production-like systems?",
            "What evidence would satisfy risk review for agent adoption?",
            "Where do current controls fail to see agent data movement?",
        ],
    },
}


def list_personas() -> list[PersonaProfile]:
    return [_build_persona(persona_id) for persona_id in PERSONA_ORDER]


def resolve_persona_id(persona_id: str) -> PersonaId:
    normalized = persona_id.strip().lower().replace("-", "_")
    if normalized in PERSONA_ALIASES:
        return PERSONA_ALIASES[normalized]
    if normalized in PERSONA_ORDER:
        return normalized
    raise ValueError(f"unknown persona: {persona_id}")


def get_persona(persona_id: str) -> PersonaProfile:
    resolved = resolve_persona_id(persona_id)
    return _build_persona(resolved)


def _build_persona(persona_id: PersonaId) -> PersonaProfile:
    payload = dict(_RAW_PERSONAS[persona_id])
    payload["id"] = persona_id
    return PersonaProfile.model_validate(payload)


def validate_persona_library() -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for profile in list_personas():
        if profile.id in seen:
            errors.append(f"duplicate persona: {profile.id}")
        seen.add(profile.id)
        if not profile.pain_points:
            errors.append(f"{profile.id}: missing pain points")
        if not profile.likely_objections:
            errors.append(f"{profile.id}: missing objections")
        if not profile.preferred_proof_artifacts:
            errors.append(f"{profile.id}: missing proof artifacts")
        if not profile.qualifying_questions:
            errors.append(f"{profile.id}: missing qualifying questions")
    return errors


def export_payload() -> dict[str, object]:
    return {
        "schema_version": "3.0",
        "privacy_profile": "source_free",
        "personas": [profile.model_dump(mode="json") for profile in list_personas()],
    }


def write_personas(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(export_payload(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
