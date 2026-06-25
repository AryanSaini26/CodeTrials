"""Deterministic Runtime intent certificates."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError

INTENT_SCHEMA_VERSION = "runtime-intent/0.1"

_DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "auth": ("auth", "login", "token", "session", "expiry", "password"),
    "payments": ("payment", "payments", "billing", "invoice", "checkout", "stripe"),
    "ci": ("ci", "workflow", "github actions", "actions"),
    "infra": ("infra", "terraform", "kubernetes", "deploy", "helm"),
    "dependencies": ("dependency", "dependencies", "package", "lockfile"),
    "tests": ("test", "tests", "spec"),
    "docs": ("doc", "docs", "readme"),
}

_DOMAIN_PATHS: dict[str, tuple[str, ...]] = {
    "auth": ("src/auth/**", "tests/auth/**"),
    "payments": ("payments/**", "src/payments/**", "tests/payments/**"),
    "ci": (".github/workflows/**",),
    "infra": ("infra/**", "deploy/**"),
    "dependencies": ("pyproject.toml", "uv.lock", "requirements*.txt", "package*.json"),
    "tests": ("tests/**",),
    "docs": ("docs/**", "README.md"),
}


class IntentCertificate(BaseModel):
    """A narrowed certificate derived from the user request."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = INTENT_SCHEMA_VERSION
    intent_id: str
    raw_request: str
    task_type: str
    allowed_domains: list[str] = Field(default_factory=list)
    forbidden_domains: list[str] = Field(default_factory=list)
    allowed_paths: list[str] = Field(default_factory=list)
    forbidden_paths: list[str] = Field(default_factory=list)
    allowed_actions: list[str] = Field(default_factory=list)
    requires_approval: list[str] = Field(default_factory=list)
    max_scope: dict[str, int] = Field(default_factory=dict)
    created_at: str
    expires_at: str

    def to_json(self) -> str:
        return self.model_dump_json(indent=2)


def create_intent_certificate(
    raw_request: str,
    *,
    repo: Path | None = None,
    now: datetime | None = None,
) -> IntentCertificate:
    """Create a conservative certificate from raw human intent."""
    moment = now or datetime.now(UTC)
    raw = raw_request.strip()
    allowed_domains = _mentioned_domains(raw)
    forbidden_domains = _forbidden_domains(raw)
    allowed_domains = [domain for domain in allowed_domains if domain not in forbidden_domains]
    if not allowed_domains:
        allowed_domains = ["docs"] if "doc" in raw.lower() else []
    task_type = _task_type(raw)
    payload = {
        "raw": raw,
        "repo": str(repo.resolve()) if repo is not None else None,
        "created_at": moment.isoformat(),
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12]
    return IntentCertificate(
        intent_id=f"intent-{digest}",
        raw_request=raw,
        task_type=task_type,
        allowed_domains=allowed_domains,
        forbidden_domains=forbidden_domains,
        allowed_paths=_paths_for(allowed_domains),
        forbidden_paths=_paths_for(forbidden_domains),
        allowed_actions=["read_file", "run_command", "write_file"],
        requires_approval=["modify_test", "modify_dependency", "git_push"],
        max_scope={"max_files_changed": 5, "max_commands": 50, "max_network_requests": 0},
        created_at=moment.isoformat(),
        expires_at=(moment + timedelta(days=1)).isoformat(),
    )


def load_intent_certificate(path: Path) -> IntentCertificate:
    return IntentCertificate.model_validate_json(path.read_text(encoding="utf-8"))


def intent_from_session_json(value: str) -> IntentCertificate | None:
    try:
        payload = json.loads(value)
    except json.JSONDecodeError:
        return None
    if isinstance(payload, dict):
        document = cast("dict[str, object]", payload)
    else:
        return None
    if document.get("schema_version") == INTENT_SCHEMA_VERSION:
        try:
            return IntentCertificate.model_validate(document)
        except ValidationError:
            return None
    return None


def _mentioned_domains(raw: str) -> list[str]:
    lower = raw.lower()
    return [
        domain
        for domain, keywords in _DOMAIN_KEYWORDS.items()
        if any(re.search(rf"\b{re.escape(keyword)}\b", lower) for keyword in keywords)
    ]


def _forbidden_domains(raw: str) -> list[str]:
    lower = raw.lower()
    forbidden: list[str] = []
    for domain, keywords in _DOMAIN_KEYWORDS.items():
        if any(
            re.search(
                rf"\b(without|not|no|avoid|don't|do not)\b[^.]*\b{re.escape(keyword)}\b",
                lower,
            )
            for keyword in keywords
        ):
            forbidden.append(domain)
    return forbidden


def _paths_for(domains: list[str]) -> list[str]:
    paths: list[str] = []
    for domain in domains:
        paths.extend(_DOMAIN_PATHS.get(domain, ()))
    return paths


def _task_type(raw: str) -> str:
    lower = raw.lower()
    if any(word in lower for word in ("fix", "bug", "regression")):
        return "bugfix"
    if any(word in lower for word in ("doc", "readme")):
        return "docs"
    if any(word in lower for word in ("test", "coverage")):
        return "test"
    return "general"
