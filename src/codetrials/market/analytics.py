"""Privacy-preserving launch analytics schema for the Public Launch Surface."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from codetrials.market.demo_request import PersonaCategory
from codetrials.risk import scan_and_redact

MarketAnalyticsCategory = Literal[
    "landing_page_view",
    "demo_request_started",
    "demo_request_submitted",
    "report_sample_viewed",
    "docs_entry_viewed",
    "outreach_sent_manual",
    "discovery_call_completed",
    "pilot_scope_generated",
    "proposal_sent_manual",
    "pilot_started",
]

MARKET_ANALYTICS_CATEGORIES: tuple[MarketAnalyticsCategory, ...] = (
    "landing_page_view",
    "demo_request_started",
    "demo_request_submitted",
    "report_sample_viewed",
    "docs_entry_viewed",
    "outreach_sent_manual",
    "discovery_call_completed",
    "pilot_scope_generated",
    "proposal_sent_manual",
    "pilot_started",
)

SourceSurface = Literal[
    "landing_page",
    "demo_request",
    "report_gallery",
    "docs_entry",
    "manual_outreach",
    "sales_call",
    "pilot_conversion",
]
ArtifactLabel = Literal[
    "local_demo",
    "sample",
    "design_partner_candidate",
    "pilot_candidate",
    "paid_assessment_candidate",
]
OutcomeBucket = Literal[
    "viewed",
    "started",
    "submitted",
    "manual_sent",
    "completed",
    "generated",
    "candidate",
]

_PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|"
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b|company_name|customer_name|repo_name|"
    r"repository_name|user_name|username|full_name|first_name|last_name|ip_address|"
    r"visitor_id|session_id|account_id|domain|hostname)"
)
_SAFE_TOKEN = re.compile(r"^[a-z0-9][a-z0-9_-]{1,64}$")


class MarketAnalyticsEvent(BaseModel):
    """A source-free, bucketed public-launch analytics event."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    event_id: str = Field(min_length=3, max_length=80)
    occurred_at: datetime
    category: MarketAnalyticsCategory
    persona_category: PersonaCategory | None = None
    source_surface: SourceSurface
    artifact_label: ArtifactLabel = "local_demo"
    funnel_stage: str = Field(min_length=2, max_length=64)
    outcome_bucket: OutcomeBucket
    metadata: dict[str, str] = Field(default_factory=dict)

    @field_validator("event_id", "funnel_stage")
    @classmethod
    def token_fields_are_safe(cls, value: str) -> str:
        _reject_private_text(value)
        normalized = value.strip().lower().replace("-", "_")
        if not _SAFE_TOKEN.fullmatch(normalized):
            raise ValueError("must be a source-free lowercase token")
        return normalized

    @field_validator("metadata")
    @classmethod
    def metadata_is_public_safe(cls, value: dict[str, str]) -> dict[str, str]:
        clean: dict[str, str] = {}
        for key, item in value.items():
            normalized_key = key.strip().lower().replace("-", "_")
            if not _SAFE_TOKEN.fullmatch(normalized_key):
                raise ValueError(f"metadata key must be a source-free token: {key}")
            _reject_private_text(normalized_key)
            _reject_private_text(item)
            if len(item) > 120:
                raise ValueError(f"metadata value is too long for public analytics: {key}")
            clean[normalized_key] = item.strip().lower().replace(" ", "_")
        return clean


def market_analytics_schema() -> dict[str, object]:
    """Return a JSON Schema for market analytics events."""

    schema = MarketAnalyticsEvent.model_json_schema()
    schema["$id"] = "https://codetrials.local/schemas/market-analytics-event.schema.json"
    schema["title"] = "CodeTrials Public Launch Analytics Event"
    schema["description"] = (
        "Source-free, bucketed launch analytics. Do not include names, emails, company names, "
        "URLs, IPs, repositories, source code, prompts, raw logs, diffs, or secrets."
    )
    return schema


def sample_market_analytics_events() -> tuple[MarketAnalyticsEvent, ...]:
    """Return deterministic, source-free sample events for every market analytics category."""

    base = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    personas: tuple[PersonaCategory | None, ...] = (
        None,
        "appsec",
        "appsec",
        "platform_lead",
        "developer_productivity",
        "appsec",
        "appsec",
        "ai_governance",
        "startup_cto",
        "startup_cto",
    )
    surfaces: tuple[SourceSurface, ...] = (
        "landing_page",
        "demo_request",
        "demo_request",
        "report_gallery",
        "docs_entry",
        "manual_outreach",
        "sales_call",
        "pilot_conversion",
        "pilot_conversion",
        "pilot_conversion",
    )
    outcomes: tuple[OutcomeBucket, ...] = (
        "viewed",
        "started",
        "submitted",
        "viewed",
        "viewed",
        "manual_sent",
        "completed",
        "generated",
        "manual_sent",
        "candidate",
    )
    return tuple(
        MarketAnalyticsEvent(
            event_id=f"market_event_{index + 1:02d}",
            occurred_at=base + timedelta(minutes=index),
            category=category,
            persona_category=personas[index],
            source_surface=surfaces[index],
            artifact_label="local_demo",
            funnel_stage=_stage_for(category),
            outcome_bucket=outcomes[index],
            metadata={"source": "sample", "privacy": "source_free"},
        )
        for index, category in enumerate(MARKET_ANALYTICS_CATEGORIES)
    )


def events_to_jsonl(events: tuple[MarketAnalyticsEvent, ...]) -> str:
    """Serialize market analytics events to JSONL."""

    return "".join(
        json.dumps(event.model_dump(mode="json"), sort_keys=True) + "\n" for event in events
    )


def parse_market_analytics_jsonl(text: str) -> tuple[MarketAnalyticsEvent, ...]:
    """Parse and validate market analytics JSONL text."""

    events: list[MarketAnalyticsEvent] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"line {line_number}: invalid json: {error}") from error
        if not isinstance(payload, dict):
            raise ValueError(f"line {line_number}: event must be an object")
        _reject_private_object(payload)
        try:
            events.append(MarketAnalyticsEvent.model_validate(payload))
        except ValidationError as error:
            messages = "; ".join(
                f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} "
                f"[{issue['type']}]"
                for issue in error.errors()
            )
            raise ValueError(f"line {line_number}: {messages or 'invalid event'}") from error
    if not events:
        raise ValueError("market analytics JSONL contains no events")
    return tuple(events)


def validate_market_analytics_jsonl(path: Path) -> list[str]:
    """Validate an analytics JSONL file and return issues instead of raising."""

    if not path.is_file():
        return [f"market analytics sample not found: {path}"]
    try:
        parse_market_analytics_jsonl(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return [str(error)]
    return []


def write_market_analytics_schema(path: Path) -> Path:
    """Write the market analytics JSON Schema."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(market_analytics_schema(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def write_market_analytics_sample(path: Path) -> Path:
    """Write deterministic source-free analytics sample events."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(events_to_jsonl(sample_market_analytics_events()), encoding="utf-8")
    return path


def _stage_for(category: MarketAnalyticsCategory) -> str:
    stage_by_category = {
        "landing_page_view": "landing",
        "demo_request_started": "demo_request",
        "demo_request_submitted": "demo_request",
        "report_sample_viewed": "sample_report",
        "docs_entry_viewed": "technical_eval",
        "outreach_sent_manual": "manual_outreach",
        "discovery_call_completed": "discovery",
        "pilot_scope_generated": "pilot_scoping",
        "proposal_sent_manual": "proposal",
        "pilot_started": "pilot",
    }
    return stage_by_category[category]


def _reject_private_text(value: str) -> None:
    if _PRIVATE_PATTERN.search(value) or scan_and_redact(value, "market-analytics").matches:
        raise ValueError(
            "market analytics must remain source-free; remove names, emails, companies, URLs, "
            "IPs, repositories, source, prompts, raw logs, diffs, or secrets"
        )


def _reject_private_object(value: Any) -> None:
    if isinstance(value, str):
        _reject_private_text(value)
        return
    if isinstance(value, dict):
        mapping = cast(dict[object, object], value)
        for key, item in mapping.items():
            _reject_private_text(str(key))
            _reject_private_object(item)
        return
    if isinstance(value, list):
        items = cast(list[object], value)
        for item in items:
            _reject_private_object(item)
        return
    if value is None or isinstance(value, bool | int | float):
        return
    raise ValueError(f"unsupported market analytics value: {type(value).__name__}")


def category_names() -> tuple[str, ...]:
    """Return category names for CLI/help/tests without exposing Literal internals."""

    return cast(tuple[str, ...], MARKET_ANALYTICS_CATEGORIES)
