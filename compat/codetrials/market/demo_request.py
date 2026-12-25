"""Source-free demo request schema and samples for the Public Launch Surface."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

PersonaCategory = Literal[
    "appsec",
    "platform_lead",
    "developer_productivity",
    "ai_governance",
    "startup_cto",
]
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
NeedBucket = Literal["unknown", "low", "medium", "high", "urgent"]
InterestBucket = Literal["unknown", "demo_only", "assessment", "pilot_candidate"]
NextStep = Literal["request_demo", "review_sample_report", "discovery_call", "pilot_scoping"]

PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|company\s*name|"
    r"customer\s*name|repo\s*name|repository\s*name)"
)


class DemoRequest(BaseModel):
    """Bucketed, source-free public demo request."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    persona_category: PersonaCategory
    company_size_bucket: CompanySizeBucket
    industry_bucket: IndustryBucket
    agent_usage: UsageBucket
    github_agent_pr_usage: UsageBucket
    mcp_usage: UsageBucket
    ci_usage: UsageBucket
    security_review_need: NeedBucket
    privacy_requirements: list[str]
    pilot_interest: InterestBucket
    preferred_next_step: NextStep

    @field_validator("privacy_requirements")
    @classmethod
    def privacy_requirements_are_public_safe(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("at least one privacy requirement is required")
        if len(value) != len(set(value)):
            raise ValueError("privacy requirements must be unique")
        for item in value:
            if not item.strip():
                raise ValueError("privacy requirements must not be blank")
            _reject_private_text(item)
        return value


def _reject_private_text(value: str) -> None:
    if PRIVATE_PATTERN.search(value):
        raise ValueError(
            "demo request must remain source-free; remove names, emails, companies, URLs, "
            "or repositories"
        )


def demo_request_schema() -> dict[str, object]:
    """Return a JSON Schema for source-free demo requests."""

    schema = DemoRequest.model_json_schema()
    schema["$id"] = "https://codetrials.local/schemas/market-demo-request.schema.json"
    schema["title"] = "CodeTrials Public Launch Demo Request"
    schema["description"] = (
        "Source-free, bucketed demo request. Do not include names, emails, company names, URLs, "
        "repository names, source code, prompts, raw logs, diffs, or secrets."
    )
    return schema


def create_demo_request_sample(persona: str = "appsec") -> DemoRequest:
    """Create a persona-specific source-free demo request sample."""

    persona_category = _normalize_persona(persona)
    security_need: NeedBucket = "high" if persona_category == "appsec" else "medium"
    next_step: NextStep = "discovery_call" if persona_category == "startup_cto" else "request_demo"
    return DemoRequest(
        persona_category=persona_category,
        company_size_bucket="unknown",
        industry_bucket="unknown",
        agent_usage="experimental",
        github_agent_pr_usage="experimental",
        mcp_usage="unknown",
        ci_usage="unknown",
        security_review_need=security_need,
        privacy_requirements=[
            "source_free",
            "no_source_code",
            "no_prompts",
            "no_raw_logs",
            "no_secrets",
        ],
        pilot_interest="assessment",
        preferred_next_step=next_step,
    )


def _normalize_persona(persona: str) -> PersonaCategory:
    normalized = persona.strip().lower().replace("-", "_")
    aliases = {
        "platform": "platform_lead",
        "dev_productivity": "developer_productivity",
        "developer_productivity": "developer_productivity",
        "governance": "ai_governance",
        "cto": "startup_cto",
    }
    normalized = aliases.get(normalized, normalized)
    allowed = {
        "appsec",
        "platform_lead",
        "developer_productivity",
        "ai_governance",
        "startup_cto",
    }
    if normalized not in allowed:
        raise ValueError(f"unsupported demo request persona: {persona}")
    return normalized  # type: ignore[return-value]


def write_demo_request_schema(path: Path) -> Path:
    """Write the demo request JSON Schema."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(demo_request_schema(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def write_demo_request_sample(path: Path, *, persona: str = "appsec") -> Path:
    """Write a source-free demo request sample."""

    sample = create_demo_request_sample(persona)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(sample.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def load_demo_request(path: Path) -> DemoRequest:
    """Load and validate a source-free demo request."""

    if not path.is_file():
        raise ValueError(f"demo request not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid demo request json: {error}") from error
    try:
        return DemoRequest.model_validate(raw)
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid demo request") from error
