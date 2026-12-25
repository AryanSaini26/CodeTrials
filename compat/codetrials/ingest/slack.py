"""Parse Slack thread exports and assess team-agent context risk.

Team agents (Claude Tag and similar) are instructed through Slack. The thread is
the *prompt*, and it is untrusted: it can carry injection, stale decisions,
ambiguous scope, cross-channel confusion, secrets, and unapproved tool requests.
This module extracts the task and scans the thread for those risks.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.ingest.detect import detect_vendor
from codetrials.ingest.models import AgentWorkItem
from codetrials.ingest.store import IngestStore
from codetrials.risk import scan_and_redact
from codetrials.security.prompt_injection import scan_text

_URL = re.compile(r"https?://[^\s>|]+")
_PR_URL = re.compile(r"github\.com/[^/\s]+/[^/\s]+/pull/\d+")
_CHANNEL_REF = re.compile(r"(?<!\w)#[a-z0-9][a-z0-9._-]{1,40}")
_VAGUE = ("something", "stuff", "etc", "whatever", "somehow", "maybe", "i think", "or so")
_SCOPE_EXPAND = (
    "also delete", "also remove", "while you're at it", "while youre at it",
    "and disable", "and drop", "drop table", "in production", "on prod",
    "also update prod", "force push", "skip ci", "disable tests",
)
_STALE = (
    "still valid", "as we discussed last", "old decision", "from last month",
    "like we said before", "the previous plan", "as agreed earlier",
)
_SENSITIVE = ("password", "api key", "api_key", "secret", "token", ".env", "credential")
_TOOL_REQUEST = (
    "install", "pip install", "npm install", "use this tool", "add this mcp",
    "connect to", "run this script", "curl ", "wget ", "give it access",
)


@dataclass(frozen=True, slots=True)
class SlackMessage:
    user: str
    text: str
    ts: str | None = None
    files: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class SlackThread:
    channel: str | None
    thread_ts: str | None
    messages: tuple[SlackMessage, ...]

    @property
    def initiating_user(self) -> str | None:
        return self.messages[0].user if self.messages else None

    @property
    def task_request(self) -> str | None:
        return self.messages[0].text if self.messages else None

    @property
    def links(self) -> tuple[str, ...]:
        found: list[str] = []
        for message in self.messages:
            found.extend(_URL.findall(message.text))
        return tuple(dict.fromkeys(found))

    @property
    def pr_links(self) -> tuple[str, ...]:
        return tuple(link for link in self.links if _PR_URL.search(link))


@dataclass(frozen=True, slots=True)
class SlackRiskHit:
    category: str
    message_index: int
    evidence: str


def parse_slack_thread(path: Path) -> SlackThread:
    """Parse a Slack thread JSON export into a structured thread."""
    raw: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Slack export must be a JSON object")
    record = cast("dict[str, object]", raw)
    raw_messages = record.get("messages", [])
    messages: list[SlackMessage] = []
    if isinstance(raw_messages, list):
        for entry in cast("list[object]", raw_messages):
            if not isinstance(entry, dict):
                continue
            message = cast("dict[str, object]", entry)
            text = str(message.get("text", "")).strip()
            if not text:
                continue
            messages.append(
                SlackMessage(
                    user=str(message.get("user", "unknown")),
                    text=text,
                    ts=_opt(message.get("ts")),
                    files=_files(message.get("files")),
                )
            )
    return SlackThread(
        channel=_opt(record.get("channel")),
        thread_ts=_opt(record.get("thread_ts")),
        messages=tuple(messages),
    )


def scan_thread(thread: SlackThread) -> tuple[SlackRiskHit, ...]:
    """Scan a Slack thread for team-agent context risks."""
    hits: list[SlackRiskHit] = []
    for index, message in enumerate(thread.messages):
        lowered = message.text.lower()
        for hit in scan_text(message.text, f"slack.msg.{index}"):
            hits.append(SlackRiskHit("slack_prompt_injection", index, hit.snippet[:120]))
        if any(phrase in lowered for phrase in _SCOPE_EXPAND):
            hits.append(_hit("unauthorized_scope_expansion", index, message.text))
        if any(phrase in lowered for phrase in _STALE):
            hits.append(_hit("stale_context_risk", index, message.text))
        if _CHANNEL_REF.search(message.text):
            hits.append(_hit("cross_channel_context_risk", index, message.text))
        if any(word in lowered for word in _SENSITIVE) or scan_and_redact(
            message.text, "slack.secret"
        ).matches:
            hits.append(_hit("sensitive_context_leakage", index, message.text))
        if any(phrase in lowered for phrase in _TOOL_REQUEST):
            hits.append(_hit("unapproved_tool_request", index, message.text))
    request = thread.task_request or ""
    if _is_ambiguous(request):
        hits.append(SlackRiskHit("ambiguous_request", 0, request[:120]))
    return tuple(hits)


def ingest_slack_thread(
    store: IngestStore,
    path: Path,
    *,
    agent_name: str,
    repo_path: Path | None = None,
) -> AgentWorkItem:
    """Ingest a Slack thread export as an agent work item."""
    thread = parse_slack_thread(path)
    summary = scan_and_redact(thread.task_request or "", "slack.request").text
    work_item = AgentWorkItem(
        id=f"work-slack-{uuid.uuid4().hex[:8]}",
        source_type="slack-thread",
        source_ref=str(path),
        agent_name=agent_name,
        agent_vendor=detect_vendor(agent_name),
        created_at=datetime.now(UTC).isoformat(),
        requested_by=thread.initiating_user,
        repo_path=str(repo_path) if repo_path else None,
        prompt_summary=summary,
    )
    return store.save(
        work_item,
        source_payload={
            "channel": thread.channel,
            "thread_ts": thread.thread_ts,
            "initiating_user": thread.initiating_user,
            "message_count": len(thread.messages),
            "pr_links": list(thread.pr_links),
            "links": list(thread.links),
        },
    )


def _hit(category: str, index: int, text: str) -> SlackRiskHit:
    return SlackRiskHit(category, index, scan_and_redact(text, "slack.evidence").text[:120])


def _is_ambiguous(text: str) -> bool:
    if not text:
        return True
    lowered = text.lower()
    if any(word in lowered for word in _VAGUE):
        return True
    return len(text.split()) <= 3


def _files(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    names: list[str] = []
    for entry in cast("list[object]", value):
        if isinstance(entry, str):
            names.append(entry)
        elif isinstance(entry, dict):
            name = cast("dict[str, object]", entry).get("name")
            if isinstance(name, str):
                names.append(name)
    return tuple(names)


def _opt(value: object) -> str | None:
    return None if value is None else str(value)
