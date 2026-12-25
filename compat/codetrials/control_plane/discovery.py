"""Discover AI-agent work across engineering systems into AgentActivity records.

Sources: local Git history and branches, GitHub repos (via the existing mining
client), and Slack exports. Activities are normalized, deduplicated, and stored
with confidence and evidence. No source code is read or uploaded — only metadata.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import cast

from codetrials.control_plane.detection import detect_agent
from codetrials.git.repo import GitError, run_git

ACTIVITY_SCHEMA_VERSION = "control-plane/agent-activity/0.1"


@dataclass(frozen=True, slots=True)
class AgentActivity:
    id: str
    source: str  # github | local-git | slack | jira | linear
    source_ref: str
    repo_full_name: str | None
    agent_name: str | None
    agent_vendor: str | None
    confidence: float
    activity_type: str  # commit | branch | pull_request | issue | comment | message
    actor: str | None
    created_at: str
    evidence: tuple[str, ...] = field(default_factory=tuple)
    linked_pr: str | None = None
    linked_issue: str | None = None
    linked_commit: str | None = None
    raw_metadata_path: str | None = None


def _activity_id(source: str, source_ref: str) -> str:
    digest = hashlib.sha256(f"{source}|{source_ref}".encode()).hexdigest()[:16]
    return f"act-{digest}"


def discover_local_git(
    repo_root: Path, *, since: str = "30d", limit: int = 500
) -> list[AgentActivity]:
    activities: list[AgentActivity] = []
    activities.extend(_local_commits(repo_root, since=since, limit=limit))
    activities.extend(_local_branches(repo_root))
    return activities


_LOG_SEP = "\x1e"
_FIELD_SEP = "\x1f"


def _local_commits(repo_root: Path, *, since: str, limit: int) -> list[AgentActivity]:
    window = since if since.endswith(("days", "day", "ago")) else f"{_since_to_git(since)}"
    fmt = _FIELD_SEP.join(["%H", "%an <%ae>", "%aI", "%s", "%b"]) + _LOG_SEP
    try:
        result = run_git(
            repo_root, "log", f"--since={window}", f"--max-count={limit}", f"--format={fmt}"
        )
    except GitError:
        return []
    if result.returncode != 0:
        return []
    activities: list[AgentActivity] = []
    for record in result.stdout.split(_LOG_SEP):
        cleaned = record.strip("\n")
        if not cleaned.strip():
            continue
        fields = cleaned.split(_FIELD_SEP)
        if len(fields) < 5:
            continue
        sha, author, created, subject, body = fields[:5]
        detection = detect_agent(author=author, title=subject, body=body)
        if detection.confidence <= 0.0:
            continue
        activities.append(
            AgentActivity(
                id=_activity_id("local-git", sha),
                source="local-git",
                source_ref=sha,
                repo_full_name=None,
                agent_name=detection.agent_name,
                agent_vendor=detection.agent_vendor,
                confidence=detection.confidence,
                activity_type="commit",
                actor=author,
                created_at=created,
                evidence=detection.evidence,
                linked_commit=sha,
            )
        )
    return activities


def _local_branches(repo_root: Path) -> list[AgentActivity]:
    try:
        result = run_git(repo_root, "branch", "--format=%(refname:short)\x1f%(objectname)")
    except GitError:
        return []
    if result.returncode != 0:
        return []
    activities: list[AgentActivity] = []
    for line in result.stdout.splitlines():
        if not line.strip() or _FIELD_SEP not in line:
            continue
        name, sha = line.split(_FIELD_SEP, 1)
        detection = detect_agent(branch=name)
        if not detection.is_agent:
            continue
        activities.append(
            AgentActivity(
                id=_activity_id("local-git-branch", name),
                source="local-git",
                source_ref=name,
                repo_full_name=None,
                agent_name=detection.agent_name,
                agent_vendor=detection.agent_vendor,
                confidence=detection.confidence,
                activity_type="branch",
                actor=None,
                created_at="",
                evidence=detection.evidence,
                linked_commit=sha,
            )
        )
    return activities


def discover_github_repo(
    repo_full_name: str, *, token: str | None = None, limit: int = 100
) -> list[AgentActivity]:
    from codetrials.mining.github_api import fetch_merged_pull_requests

    pulls = fetch_merged_pull_requests(repo_full_name, token=token, limit=limit)
    activities: list[AgentActivity] = []
    for pull in pulls:
        detection = detect_agent(title=pull.title, body=pull.body)
        if detection.confidence <= 0.0:
            continue
        ref = f"{repo_full_name}#{pull.number}"
        activities.append(
            AgentActivity(
                id=_activity_id("github", ref),
                source="github",
                source_ref=ref,
                repo_full_name=repo_full_name,
                agent_name=detection.agent_name,
                agent_vendor=detection.agent_vendor,
                confidence=detection.confidence,
                activity_type="pull_request",
                actor=None,
                created_at=pull.merged_at,
                evidence=detection.evidence,
                linked_pr=ref,
            )
        )
    return activities


def discover_slack_export(path: Path) -> list[AgentActivity]:
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    messages = _slack_messages(raw)
    activities: list[AgentActivity] = []
    for index, message in enumerate(messages):
        text = str(message.get("text", ""))
        user = str(message.get("user", message.get("username", "")))
        detection = detect_agent(author=user, body=text)
        if not detection.is_agent:
            continue
        ref = str(message.get("ts", f"slack-{index}"))
        activities.append(
            AgentActivity(
                id=_activity_id("slack", ref),
                source="slack",
                source_ref=ref,
                repo_full_name=None,
                agent_name=detection.agent_name,
                agent_vendor=detection.agent_vendor,
                confidence=detection.confidence,
                activity_type="message",
                actor=user or None,
                created_at=ref,
                evidence=detection.evidence,
            )
        )
    return activities


def _slack_messages(raw: object) -> list[dict[str, object]]:
    if isinstance(raw, list):
        return [cast("dict[str, object]", m) for m in cast("list[object]", raw)
                if isinstance(m, dict)]
    if isinstance(raw, dict):
        msgs = cast("dict[str, object]", raw).get("messages")
        if isinstance(msgs, list):
            return [cast("dict[str, object]", m) for m in cast("list[object]", msgs)
                    if isinstance(m, dict)]
    return []


def dedup(activities: list[AgentActivity]) -> list[AgentActivity]:
    seen: dict[str, AgentActivity] = {}
    for activity in activities:
        existing = seen.get(activity.id)
        if existing is None or activity.confidence > existing.confidence:
            seen[activity.id] = activity
    return sorted(seen.values(), key=lambda a: (-a.confidence, a.source, a.source_ref))


def _since_to_git(since: str) -> str:
    # Accept "30d", "2w", "90days" -> a git --since friendly string.
    since = since.strip()
    if since.endswith("d") and since[:-1].isdigit():
        return f"{since[:-1]} days ago"
    if since.endswith("w") and since[:-1].isdigit():
        return f"{since[:-1]} weeks ago"
    return since


def write_discovery(activities: list[AgentActivity], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": ACTIVITY_SCHEMA_VERSION,
        "count": len(activities),
        "activities": [asdict(a) for a in activities],
    }
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for activity in activities:
        object.__setattr__(activity, "raw_metadata_path", str(out_path))
    return out_path


def load_discovery(path: Path) -> list[AgentActivity]:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    out: list[AgentActivity] = []
    for item in cast("list[object]", raw.get("activities", [])):
        if not isinstance(item, dict):
            continue
        data = cast("dict[str, object]", item)
        out.append(
            AgentActivity(
                id=str(data["id"]),
                source=str(data["source"]),
                source_ref=str(data["source_ref"]),
                repo_full_name=cast("str | None", data.get("repo_full_name")),
                agent_name=cast("str | None", data.get("agent_name")),
                agent_vendor=cast("str | None", data.get("agent_vendor")),
                confidence=float(cast("float", data.get("confidence", 0.0))),
                activity_type=str(data.get("activity_type", "unknown")),
                actor=cast("str | None", data.get("actor")),
                created_at=str(data.get("created_at", "")),
                evidence=tuple(str(e) for e in cast("list[object]", data.get("evidence", []))),
                linked_pr=cast("str | None", data.get("linked_pr")),
                linked_issue=cast("str | None", data.get("linked_issue")),
                linked_commit=cast("str | None", data.get("linked_commit")),
                raw_metadata_path=cast("str | None", data.get("raw_metadata_path")),
            )
        )
    return out
