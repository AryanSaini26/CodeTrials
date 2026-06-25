"""Runtime session records and constructors."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime

from codetrials.db.models import RuntimeSessionRecord

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp."""
    return datetime.now(UTC).isoformat()


def runtime_session_id(agent_name: str, *, now: datetime | None = None) -> str:
    """Create a stable, sortable runtime session identifier."""
    moment = now or datetime.now(UTC)
    slug = _slug(agent_name) or "agent"
    return f"runtime-{slug}-{moment.strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"


def create_runtime_session_record(
    *,
    agent_name: str,
    raw_intent: str,
    repo_id: str,
    agent_version: str | None = None,
    requester: str | None = None,
    org_id: str | None = None,
    project_id: str | None = None,
    policy_id: str | None = None,
    sandbox_id: str | None = None,
    normalized_intent: dict[str, object] | None = None,
) -> RuntimeSessionRecord:
    """Create an initialized runtime session record for persistence."""
    created_at = utc_now()
    normalized = normalized_intent or {
        "schema_version": "runtime-intent/0.1",
        "source": "runtime-session-cli",
        "summary": raw_intent.strip(),
    }
    return RuntimeSessionRecord(
        id=runtime_session_id(agent_name),
        org_id=org_id,
        project_id=project_id,
        repo_id=repo_id,
        agent_name=agent_name,
        agent_version=agent_version,
        requester=requester,
        raw_intent=raw_intent,
        normalized_intent_json=json.dumps(normalized, sort_keys=True),
        status="open",
        policy_id=policy_id,
        sandbox_id=sandbox_id,
        created_at=created_at,
        closed_at=None,
    )


def _slug(value: str) -> str:
    return _SLUG_RE.sub("-", value.lower()).strip("-")
