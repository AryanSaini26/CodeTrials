"""Source-free buyer intake model for Launch Kit discovery."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from codetrials.launch.personas import PersonaId, get_persona, resolve_persona_id

CompanySizeBucket = Literal["unknown", "1_50", "51_200", "201_1000", "1001_5000", "5000_plus"]
IndustryBucket = Literal[
    "unknown",
    "software",
    "financial_services",
    "healthcare",
    "public_sector",
    "regulated",
    "other",
]
UsageBucket = Literal["unknown", "none", "experimental", "active", "advanced"]
AccessBucket = Literal["unknown", "none", "read_only", "limited", "broad"]
OwnerBucket = Literal[
    "unknown",
    "appsec",
    "platform",
    "security_engineering",
    "ai_governance",
    "cto",
    "ciso",
]

_PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|company\s*name|customer\s*name)"
)


class LaunchIntake(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.0"] = "3.0"
    persona_category: PersonaId
    company_size_bucket: CompanySizeBucket
    industry_bucket: IndustryBucket
    agents_used: list[str] = Field(min_length=1)
    github_usage: UsageBucket
    mcp_usage: UsageBucket
    ci_usage: UsageBucket
    secrets_access: AccessBucket
    production_access: AccessBucket
    agent_pr_usage: UsageBucket
    agent_command_usage: UsageBucket
    agent_tool_usage: UsageBucket
    security_owner: OwnerBucket
    governance_owner: OwnerBucket
    pilot_blockers: list[str] = Field(min_length=1)
    privacy_requirements: list[str] = Field(min_length=1)
    success_goal: str

    @field_validator(
        "agents_used",
        "pilot_blockers",
        "privacy_requirements",
    )
    @classmethod
    def list_values_are_public_safe(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("intake list values must not be blank")
        for item in value:
            _reject_private_text(item)
        return value

    @field_validator("success_goal")
    @classmethod
    def success_goal_is_public_safe(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("success_goal must not be blank")
        _reject_private_text(value)
        return value


def _reject_private_text(value: str) -> None:
    if _PRIVATE_PATTERN.search(value):
        raise ValueError("intake must remain source-free; remove names, emails, companies, or URLs")


def create_intake(profile: str) -> LaunchIntake:
    persona_id = resolve_persona_id(profile)
    persona = get_persona(persona_id)
    owner = _owner_for_persona(persona_id)
    governance_owner: OwnerBucket = "ai_governance" if persona_id == "ai_governance" else "unknown"
    if persona_id == "ciso":
        governance_owner = "ciso"
    return LaunchIntake(
        persona_category=persona.id,
        company_size_bucket="unknown",
        industry_bucket="unknown",
        agents_used=["unknown"],
        github_usage="unknown",
        mcp_usage="unknown",
        ci_usage="unknown",
        secrets_access="unknown",
        production_access="unknown",
        agent_pr_usage="unknown",
        agent_command_usage="unknown",
        agent_tool_usage="unknown",
        security_owner=owner,
        governance_owner=governance_owner,
        pilot_blockers=["unknown"],
        privacy_requirements=[
            "source_free",
            "no_source_code",
            "no_prompts",
            "no_raw_logs",
            "no_secrets",
        ],
        success_goal=f"Assess AI coding agent security posture for {persona.title.lower()} buyers.",
    )


def _owner_for_persona(persona_id: PersonaId) -> OwnerBucket:
    if persona_id == "appsec":
        return "appsec"
    if persona_id == "platform_lead":
        return "platform"
    if persona_id == "security_engineering_manager":
        return "security_engineering"
    if persona_id == "startup_cto":
        return "cto"
    if persona_id == "ciso":
        return "ciso"
    return "unknown"


def write_intake(path: Path, intake: LaunchIntake) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(intake.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def load_intake(path: Path) -> LaunchIntake:
    if not path.is_file():
        raise ValueError(f"intake not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid intake json: {error}") from error
    try:
        return LaunchIntake.model_validate(raw)
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid intake") from error


def explain_intake(intake: LaunchIntake) -> str:
    persona = get_persona(intake.persona_category)
    blockers = ", ".join(intake.pilot_blockers)
    privacy = ", ".join(intake.privacy_requirements)
    return (
        f"# Launch Intake Explanation\n\n"
        f"Persona: `{intake.persona_category}` — {persona.title}.\n\n"
        "This intake is source-free: it uses buckets and role categories instead of real names, "
        "emails, company names, repository names, source snippets, prompts, logs, URLs, or "
        "secrets.\n\n"
        f"- Agent usage: GitHub `{intake.github_usage}`, MCP `{intake.mcp_usage}`, "
        f"CI `{intake.ci_usage}`.\n"
        f"- Access risk: secrets `{intake.secrets_access}`, production "
        f"`{intake.production_access}`.\n"
        f"- Owners: security `{intake.security_owner}`, governance `{intake.governance_owner}`.\n"
        f"- Pilot blockers: {blockers}.\n"
        f"- Privacy requirements: {privacy}.\n"
        f"- Success goal: {intake.success_goal}\n"
    )
