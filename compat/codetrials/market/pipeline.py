"""Founder-led local pipeline tracking for the Public Launch Surface."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from codetrials.market.demo_request import CompanySizeBucket, IndustryBucket, PersonaCategory
from codetrials.risk import scan_and_redact

PipelineStage = Literal[
    "target",
    "contacted",
    "discovery",
    "demo",
    "pilot_scoping",
    "proposal",
    "pilot",
    "closed_won",
    "closed_lost",
    "nurture",
]
SourceCategory = Literal[
    "unknown",
    "warm_intro",
    "inbound",
    "outbound",
    "community",
    "existing_network",
    "partner",
]
QualificationBucket = Literal["unknown", "low", "medium", "high", "disqualified"]
LastTouchBucket = Literal["none", "today", "this_week", "this_month", "stale"]
NextActionCategory = Literal[
    "none",
    "send_intro",
    "schedule_discovery",
    "run_demo",
    "send_sample_report",
    "scope_pilot",
    "follow_up",
    "close",
]

PIPELINE_STAGES: tuple[str, ...] = (
    "target",
    "contacted",
    "discovery",
    "demo",
    "pilot_scoping",
    "proposal",
    "pilot",
    "closed_won",
    "closed_lost",
    "nurture",
)

_PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|company\s*name|"
    r"customer\s*name|repo\s*name|repository\s*name)"
)
_LOCAL_ARTIFACT = re.compile(r"^[A-Za-z0-9._/\-#]+$")
_NOTES_HASH = re.compile(r"^sha256:[a-f0-9]{64}$")


def _empty_leads() -> list[PipelineLead]:
    return []


class PipelineLead(BaseModel):
    """One category-only local pipeline lead."""

    model_config = ConfigDict(extra="forbid")

    lead_id: str
    persona_category: PersonaCategory
    company_size_bucket: CompanySizeBucket = "unknown"
    industry_bucket: IndustryBucket = "unknown"
    source_category: SourceCategory = "unknown"
    stage: PipelineStage
    qualification_bucket: QualificationBucket = "unknown"
    last_touch_bucket: LastTouchBucket = "none"
    next_action_category: NextActionCategory = "schedule_discovery"
    notes_hash: str | None = None
    artifact_links: list[str] = Field(default_factory=list)

    @field_validator("lead_id")
    @classmethod
    def lead_id_is_stable(cls, value: str) -> str:
        if not re.fullmatch(r"lead-[0-9]{4}", value):
            raise ValueError("lead_id must match lead-0001 format")
        return value

    @field_validator("notes_hash")
    @classmethod
    def notes_hash_is_redacted(cls, value: str | None) -> str | None:
        if value is not None and not _NOTES_HASH.fullmatch(value):
            raise ValueError("notes_hash must be a sha256 digest reference")
        return value

    @field_validator("artifact_links")
    @classmethod
    def artifact_links_are_local_and_safe(cls, value: list[str]) -> list[str]:
        deduped: list[str] = []
        for link in value:
            if not link.strip():
                raise ValueError("artifact links must not be blank")
            _reject_private_text(link)
            if (
                link.startswith("/")
                or ".." in Path(link).parts
                or not _LOCAL_ARTIFACT.fullmatch(link)
            ):
                raise ValueError("artifact links must be local relative paths")
            if link not in deduped:
                deduped.append(link)
        return deduped


class MarketPipeline(BaseModel):
    """Local source-free founder-led pipeline."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    label: Literal["local_demo / sample"] = "local_demo / sample"
    leads: list[PipelineLead] = Field(default_factory=_empty_leads)

    @field_validator("leads")
    @classmethod
    def lead_ids_are_unique(cls, value: list[PipelineLead]) -> list[PipelineLead]:
        lead_ids = [lead.lead_id for lead in value]
        if len(lead_ids) != len(set(lead_ids)):
            raise ValueError("lead_id values must be unique")
        return value


def _reject_private_text(value: str) -> None:
    if _PRIVATE_PATTERN.search(value) or scan_and_redact(value, "market-pipeline").matches:
        raise ValueError(
            "pipeline data must remain source-free; remove names, emails, companies, URLs, "
            "repositories, raw notes, or secrets"
        )


def create_pipeline() -> MarketPipeline:
    """Create an empty local pipeline."""

    return MarketPipeline()


def pipeline_to_json(pipeline: MarketPipeline) -> str:
    """Serialize the pipeline as stable JSON."""

    return json.dumps(pipeline.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"


def write_pipeline(path: Path, pipeline: MarketPipeline | None = None) -> Path:
    """Write a pipeline file."""

    payload = pipeline if pipeline is not None else create_pipeline()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(pipeline_to_json(payload), encoding="utf-8")
    return path


def load_pipeline(path: Path) -> MarketPipeline:
    """Load and validate a pipeline file."""

    if not path.is_file():
        raise ValueError(f"pipeline not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid pipeline json: {error}") from error
    try:
        return MarketPipeline.model_validate(raw)
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid pipeline") from error


def validate_pipeline(path: Path) -> list[str]:
    """Return pipeline validation issues."""

    try:
        load_pipeline(path)
    except ValueError as error:
        return [str(error)]
    return []


def _next_lead_id(pipeline: MarketPipeline) -> str:
    max_id = 0
    for lead in pipeline.leads:
        max_id = max(max_id, int(lead.lead_id.removeprefix("lead-")))
    return f"lead-{max_id + 1:04d}"


def add_lead(
    path: Path,
    *,
    persona: str,
    stage: str,
    source: str,
    company_size_bucket: str = "unknown",
    industry_bucket: str = "unknown",
    qualification_bucket: str = "unknown",
    last_touch_bucket: str = "none",
    next_action_category: str = "schedule_discovery",
    artifact_links: list[str] | None = None,
) -> PipelineLead:
    """Add a category-only lead to a pipeline file."""

    pipeline = load_pipeline(path) if path.exists() else create_pipeline()
    lead = PipelineLead.model_validate(
        {
            "artifact_links": artifact_links or [],
            "company_size_bucket": company_size_bucket,
            "industry_bucket": industry_bucket,
            "last_touch_bucket": last_touch_bucket,
            "lead_id": _next_lead_id(pipeline),
            "next_action_category": next_action_category,
            "persona_category": persona,
            "qualification_bucket": qualification_bucket,
            "source_category": source,
            "stage": stage,
        }
    )
    pipeline.leads.append(lead)
    pipeline = MarketPipeline.model_validate(pipeline.model_dump(mode="json"))
    write_pipeline(path, pipeline)
    return lead


def move_lead(path: Path, lead_id: str, *, stage: str) -> PipelineLead:
    """Move an existing lead to another stage."""

    pipeline = load_pipeline(path)
    updated: PipelineLead | None = None
    for index, lead in enumerate(pipeline.leads):
        if lead.lead_id == lead_id:
            payload = lead.model_dump(mode="json")
            payload["stage"] = stage
            updated = PipelineLead.model_validate(payload)
            pipeline.leads[index] = updated
            break
    if updated is None:
        raise ValueError(f"lead not found: {lead_id}")
    pipeline = MarketPipeline.model_validate(pipeline.model_dump(mode="json"))
    write_pipeline(path, pipeline)
    return updated


def pipeline_summary_markdown(pipeline: MarketPipeline) -> str:
    """Render a source-free pipeline summary."""

    by_stage: Counter[str] = Counter(lead.stage for lead in pipeline.leads)
    by_persona: Counter[str] = Counter(lead.persona_category for lead in pipeline.leads)
    by_source: Counter[str] = Counter(lead.source_category for lead in pipeline.leads)
    next_actions: Counter[str] = Counter(lead.next_action_category for lead in pipeline.leads)

    def rows(counter: Counter[str], keys: tuple[str, ...] | None = None) -> list[str]:
        ordered = keys if keys is not None else tuple(sorted(counter))
        return [f"- {key}: {counter.get(key, 0)}" for key in ordered if counter.get(key, 0)]

    lines = [
        "# Public Launch Surface Pipeline Summary",
        "",
        "Label: local_demo / sample. Source-free category-only pipeline summary.",
        "",
        f"Total leads: {len(pipeline.leads)}",
        "",
        "## By Stage",
        "",
    ]
    lines.extend(rows(by_stage, PIPELINE_STAGES) or ["- none: 0"])
    lines.extend(["", "## By Persona", ""])
    lines.extend(rows(by_persona) or ["- none: 0"])
    lines.extend(["", "## By Source", ""])
    lines.extend(rows(by_source) or ["- none: 0"])
    lines.extend(["", "## Next Actions", ""])
    lines.extend(rows(next_actions) or ["- none: 0"])
    lines.extend(
        [
            "",
            "## Privacy",
            "",
            "This file intentionally excludes names, emails, companies, URLs, repositories, raw "
            "notes, raw logs, prompts, diffs, source code, and secrets.",
            "",
        ]
    )
    return "\n".join(lines)


def write_pipeline_summary(source: Path, out: Path) -> Path:
    """Write a Markdown pipeline summary."""

    pipeline = load_pipeline(source)
    text = pipeline_summary_markdown(pipeline)
    issues = validate_pipeline_summary_text(text)
    if issues:
        raise ValueError(f"invalid pipeline summary: {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def validate_pipeline_summary_text(text: str) -> list[str]:
    """Validate a source-free pipeline summary."""

    issues: list[str] = []
    lowered = text.lower()
    if "local_demo" not in lowered or "sample" not in lowered:
        issues.append("missing local_demo/sample label")
    if "source-free" not in lowered:
        issues.append("missing source-free privacy language")
    if _PRIVATE_PATTERN.search(text):
        issues.append("contains private-contact text")
    if scan_and_redact(text, "market-pipeline-summary").matches:
        issues.append("contains secret-like text")
    return sorted(set(issues))
