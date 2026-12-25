"""Source-question intake and normalization for TrustOps v4.5."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from collections.abc import Iterable, Mapping
from io import StringIO
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import sha
from codetrials.trustops.models import SourceFreeModel
from codetrials.trustops.privacy import assert_trustops_public_artifact

QuestionFormat = Literal["csv", "markdown", "json", "text", "xlsx", "docx", "pdf"]

QUESTION_CATEGORIES: tuple[str, ...] = (
    "agent_identity",
    "human_sponsorship",
    "delegated_authority",
    "authentication",
    "authorization",
    "tool_access",
    "mcp",
    "a2a",
    "github_ci",
    "data_handling",
    "isolation",
    "pii",
    "secrets",
    "prompt_injection",
    "generated_code",
    "sandboxing",
    "logging",
    "monitoring",
    "revocation",
    "incident_response",
    "reliability",
    "transparency",
    "third_party_access",
    "testing",
    "compliance_mapping",
    "non_agent_general_security",
)

_CATEGORY_KEYWORDS: Mapping[str, tuple[str, ...]] = {
    "agent_identity": ("identity", "agent id", "who is the agent", "passport"),
    "human_sponsorship": ("owner", "sponsor", "human", "accountable"),
    "delegated_authority": ("delegate", "delegated", "authority", "autonomy"),
    "authentication": ("authentication", "authenticate", "login"),
    "authorization": ("authorization", "authorize", "permission", "scope"),
    "tool_access": ("tool", "tools", "function", "capability"),
    "mcp": ("mcp", "model context protocol"),
    "a2a": ("a2a", "agent-to-agent", "agent to agent"),
    "github_ci": ("github", "pull request", "ci", "workflow"),
    "data_handling": ("data", "retention", "storage"),
    "isolation": ("isolation", "tenant", "boundary"),
    "pii": ("pii", "personal data", "privacy"),
    "secrets": ("secret", "token", "credential", "key"),
    "prompt_injection": ("prompt injection", "instruction injection", "jailbreak"),
    "generated_code": ("generated code", "code change", "patch"),
    "sandboxing": ("sandbox", "container", "worktree"),
    "logging": ("logging", "logs", "audit log"),
    "monitoring": ("monitor", "monitoring", "telemetry"),
    "revocation": ("revoke", "revocation", "kill switch"),
    "incident_response": ("incident", "response", "forensics"),
    "reliability": ("reliability", "repeatability", "flaky"),
    "transparency": ("transparency", "explain", "proof"),
    "third_party_access": ("third party", "vendor", "external"),
    "testing": ("test", "verification", "evaluation"),
    "compliance_mapping": ("compliance", "nist", "owasp", "aiuc", "control"),
}


class SourceQuestion(BaseModel):
    """A source-free normalized question record."""

    model_config = ConfigDict(extra="forbid")

    question_id: str
    input_hash: str
    original_format: QuestionFormat
    question_category: str
    agent_relevant: bool
    requirement_ids: list[str]
    duplicate_of: str | None = None
    related_group: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-source-question.json")
        return payload


class IntakeResult(SourceFreeModel):
    """Source-free intake result over one private/fixture review input."""

    input_format: QuestionFormat
    source_hash: str
    question_count: int
    agent_relevant_count: int
    categories: dict[str, int]
    questions: list[dict[str, object]]
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-intake-result.json")
        return payload


def parse_questions(raw: str, *, input_format: QuestionFormat) -> IntakeResult:
    """Parse raw review text in memory and return only source-free normalized records."""

    if input_format in {"xlsx", "docx", "pdf"}:
        return IntakeResult(
            input_format=input_format,
            source_hash=sha(raw),
            question_count=0,
            agent_relevant_count=0,
            categories={},
            questions=[],
            reason_codes=["TRUSTOPS_UNSUPPORTED_FORMAT"],
        )
    questions = list(_extract_questions(raw, input_format=input_format))
    seen: dict[str, str] = {}
    normalized: list[SourceQuestion] = []
    groups: dict[str, int] = defaultdict(int)
    for index, question in enumerate(questions, start=1):
        question_hash = sha(question.strip().lower())
        category = classify_question(question)
        groups[category] += 1
        duplicate_of = seen.get(question_hash)
        question_id = f"q-{index:04d}"
        if duplicate_of is None:
            seen[question_hash] = question_id
        reason_codes = (
            ["TRUSTOPS_AGENT_QUESTION_NOT_DETECTED"] if not _agent_relevant(category) else []
        )
        if duplicate_of is not None:
            reason_codes.append("TRUSTOPS_DUPLICATE_QUESTION")
        normalized.append(
            SourceQuestion(
                question_id=question_id,
                input_hash=question_hash,
                original_format=input_format,
                question_category=category,
                agent_relevant=_agent_relevant(category),
                requirement_ids=[f"req-{category}"] if _agent_relevant(category) else [],
                duplicate_of=duplicate_of,
                related_group=f"group-{category}",
                reason_codes=reason_codes,
            )
        )
    payloads = [question.to_public_dict() for question in normalized]
    result = IntakeResult(
        input_format=input_format,
        source_hash=sha(raw),
        question_count=len(payloads),
        agent_relevant_count=sum(1 for question in normalized if question.agent_relevant),
        categories=dict(sorted(groups.items())),
        questions=payloads,
        reason_codes=[] if payloads else ["TRUSTOPS_AMBIGUOUS_QUESTION"],
    )
    result.to_public_dict()
    return result


def classify_question(question: str) -> str:
    """Classify a review question into a stable agent-security category."""

    lowered = question.lower()
    for category, keywords in _CATEGORY_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return category
    return "non_agent_general_security"


def _extract_questions(raw: str, *, input_format: QuestionFormat) -> Iterable[str]:
    if input_format == "json":
        document: object = json.loads(raw)
        if isinstance(document, list):
            for item in cast("list[object]", document):
                if isinstance(item, str):
                    yield item
                elif isinstance(item, Mapping):
                    item_map = cast("Mapping[str, object]", item)
                    text = item_map.get("question") or item_map.get("text")
                    if isinstance(text, str):
                        yield text
        elif isinstance(document, Mapping):
            document_map = cast("Mapping[str, object]", document)
            items = document_map.get("questions", [])
            if isinstance(items, list):
                for item in cast("list[object]", items):
                    if isinstance(item, str):
                        yield item
                    elif isinstance(item, Mapping):
                        item_map = cast("Mapping[str, object]", item)
                        text = item_map.get("question") or item_map.get("text")
                        if isinstance(text, str):
                            yield text
        return
    if input_format == "csv":
        reader = csv.DictReader(StringIO(raw))
        for row in reader:
            text = row.get("question") or row.get("text") or next(iter(row.values()), "")
            if text:
                yield text
        return
    for line in raw.splitlines():
        text = line.strip().lstrip("-*0123456789. ")
        if text:
            yield text


def _agent_relevant(category: str) -> bool:
    return category != "non_agent_general_security"
