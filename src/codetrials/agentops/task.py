"""AgentOps task model.

A task is a public-safe description of a unit of work an AI coding agent could perform. Public
fields carry only categories, buckets, hashes, and a templated summary — never raw issue/PR text,
source, diffs, file paths, repo names, or secrets. The optional ``raw_private_ref`` is an opaque
local hash that can point to private detail held outside public artifacts.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from typing import cast

from codetrials.agentops.reasons import TASK_CATEGORIES

SCHEMA_VERSION = "1.0"

TASK_SOURCES: tuple[str, ...] = (
    "git_history",
    "github_issue",
    "github_pr",
    "fixture",
    "manual",
)

RISK_DOMAINS: tuple[str, ...] = (
    "standard",
    "auth",
    "payment",
    "ci",
    "infra",
    "security",
    "unknown",
)

COMPLEXITY_BUCKETS: tuple[str, ...] = ("low", "medium", "high", "unknown")

GUARDRAIL_DEFAULT = "standard"

# Public-safe keys only. Anything not in this set is forbidden in a public task artifact.
_FORBIDDEN_KEYS: frozenset[str] = frozenset({
    "path",
    "file_path",
    "paths",
    "diff",
    "raw_diff",
    "source_code",
    "title",
    "body",
    "pr_body",
    "issue_body",
    "prompt",
    "log",
    "raw_log",
    "repo_name",
    "company",
    "username",
    "email",
    "secret",
    "token",
})


class TaskError(ValueError):
    pass


def _empty_counts() -> dict[str, int]:
    return {}


@dataclass(frozen=True, slots=True)
class TaskSignals:
    """Public-safe classification signals (buckets and flags only)."""

    file_category_counts: dict[str, int] = field(default_factory=_empty_counts)
    total_files: int = 0
    total_lines_bucket: str = "unknown"
    touches_tests: bool = False
    touches_docs: bool = False
    touches_ci: bool = False
    touches_auth: bool = False
    touches_payment: bool = False
    touches_infra: bool = False
    touches_database: bool = False
    touches_dependencies: bool = False
    touches_security: bool = False
    title_keyword_buckets: tuple[str, ...] = ()
    label_buckets: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["title_keyword_buckets"] = list(self.title_keyword_buckets)
        data["label_buckets"] = list(self.label_buckets)
        return data


@dataclass(frozen=True, slots=True)
class Task:
    task_id: str
    schema_version: str
    source: str
    task_category: str
    risk_domain: str
    complexity_bucket: str
    repo_ref_hash: str
    intent_hash: str
    guardrail_profile: str
    public_safe_summary: str
    expected_checks: tuple[str, ...] = ()
    signals: TaskSignals = field(default_factory=TaskSignals)
    raw_private_ref: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "task_id": self.task_id,
            "schema_version": self.schema_version,
            "source": self.source,
            "task_category": self.task_category,
            "risk_domain": self.risk_domain,
            "complexity_bucket": self.complexity_bucket,
            "repo_ref_hash": self.repo_ref_hash,
            "intent_hash": self.intent_hash,
            "guardrail_profile": self.guardrail_profile,
            "public_safe_summary": self.public_safe_summary,
            "expected_checks": list(self.expected_checks),
            "signals": self.signals.to_dict(),
            "raw_private_ref": self.raw_private_ref,
        }


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_task(
    *,
    source: str,
    intent_material: str,
    repo_ref_hash: str,
    signals: TaskSignals,
    task_category: str = "unknown",
    risk_domain: str = "unknown",
    complexity_bucket: str = "unknown",
    guardrail_profile: str = GUARDRAIL_DEFAULT,
    expected_checks: tuple[str, ...] = (),
    raw_private_ref: str | None = None,
    summary: str | None = None,
) -> Task:
    intent_hash = _sha(intent_material)
    task_id = f"cttask_{intent_hash[:12]}"
    private_ref = raw_private_ref if raw_private_ref is not None else _sha(intent_material)[:16]
    public_summary = summary or _summary(task_category, risk_domain, complexity_bucket)
    return Task(
        task_id=task_id,
        schema_version=SCHEMA_VERSION,
        source=source,
        task_category=task_category,
        risk_domain=risk_domain,
        complexity_bucket=complexity_bucket,
        repo_ref_hash=repo_ref_hash,
        intent_hash=intent_hash,
        guardrail_profile=guardrail_profile,
        public_safe_summary=public_summary,
        expected_checks=expected_checks,
        signals=signals,
        raw_private_ref=private_ref,
    )


def _summary(category: str, risk_domain: str, complexity: str) -> str:
    return f"{category} task in {risk_domain} domain, {complexity} complexity"


def signals_from_dict(raw: dict[str, object]) -> TaskSignals:
    counts_raw = cast("dict[str, object]", raw.get("file_category_counts", {}))
    counts = {str(k): int(cast("int", v)) for k, v in counts_raw.items()}
    return TaskSignals(
        file_category_counts=counts,
        total_files=int(cast("int", raw.get("total_files", 0))),
        total_lines_bucket=str(raw.get("total_lines_bucket", "unknown")),
        touches_tests=bool(raw.get("touches_tests", False)),
        touches_docs=bool(raw.get("touches_docs", False)),
        touches_ci=bool(raw.get("touches_ci", False)),
        touches_auth=bool(raw.get("touches_auth", False)),
        touches_payment=bool(raw.get("touches_payment", False)),
        touches_infra=bool(raw.get("touches_infra", False)),
        touches_database=bool(raw.get("touches_database", False)),
        touches_dependencies=bool(raw.get("touches_dependencies", False)),
        touches_security=bool(raw.get("touches_security", False)),
        title_keyword_buckets=tuple(
            str(x) for x in cast("list[object]", raw.get("title_keyword_buckets", []))
        ),
        label_buckets=tuple(str(x) for x in cast("list[object]", raw.get("label_buckets", []))),
    )


def task_from_dict(raw: dict[str, object]) -> Task:
    return Task(
        task_id=str(raw["task_id"]),
        schema_version=str(raw.get("schema_version", SCHEMA_VERSION)),
        source=str(raw.get("source", "manual")),
        task_category=str(raw.get("task_category", "unknown")),
        risk_domain=str(raw.get("risk_domain", "unknown")),
        complexity_bucket=str(raw.get("complexity_bucket", "unknown")),
        repo_ref_hash=str(raw.get("repo_ref_hash", "")),
        intent_hash=str(raw.get("intent_hash", "")),
        guardrail_profile=str(raw.get("guardrail_profile", GUARDRAIL_DEFAULT)),
        public_safe_summary=str(raw.get("public_safe_summary", "")),
        expected_checks=tuple(str(x) for x in cast("list[object]", raw.get("expected_checks", []))),
        signals=signals_from_dict(cast("dict[str, object]", raw.get("signals", {}))),
        raw_private_ref=str(raw.get("raw_private_ref", "")),
    )


def validate_task(task: Task) -> list[str]:
    errors: list[str] = []
    if not task.task_id.startswith("cttask_"):
        errors.append("task_id must start with cttask_")
    if task.source not in TASK_SOURCES:
        errors.append(f"unknown source: {task.source}")
    if task.task_category not in TASK_CATEGORIES:
        errors.append(f"unknown task_category: {task.task_category}")
    if task.risk_domain not in RISK_DOMAINS:
        errors.append(f"unknown risk_domain: {task.risk_domain}")
    if task.complexity_bucket not in COMPLEXITY_BUCKETS:
        errors.append(f"unknown complexity_bucket: {task.complexity_bucket}")
    return errors


def find_forbidden_keys(task: Task) -> list[str]:
    found: list[str] = []

    def _walk(obj: object) -> None:
        if isinstance(obj, dict):
            for key, value in cast("dict[str, object]", obj).items():
                if key in _FORBIDDEN_KEYS:
                    found.append(key)
                _walk(value)
        elif isinstance(obj, list):
            for item in cast("list[object]", obj):
                _walk(item)

    _walk(task.to_dict())
    return found
