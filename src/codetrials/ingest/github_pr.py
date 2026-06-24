"""Ingest a GitHub pull request as an agent work item."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime
from typing import cast

from codetrials.ingest.detect import detect_agent_from_signals, detect_vendor
from codetrials.ingest.models import AgentWorkItem
from codetrials.ingest.store import IngestStore
from codetrials.mining.github_api import GitHubError, Opener, default_opener

_API = "https://api.github.com"
_PR_URL = re.compile(
    r"github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)/pull/(?P<number>\d+)"
)


def parse_pr_url(url: str) -> tuple[str, str, int]:
    """Extract (owner, repo, number) from a GitHub PR URL."""
    match = _PR_URL.search(url)
    if match is None:
        raise ValueError(f"not a GitHub PR URL: {url}")
    return match["owner"], match["repo"], int(match["number"])


def ingest_github_pr(
    store: IngestStore,
    url: str,
    *,
    agent_name: str | None = None,
    token: str | None = None,
    opener: Opener | None = None,
) -> AgentWorkItem:
    """Fetch a PR's metadata and diff and store it as a work item."""
    owner, repo, number = parse_pr_url(url)
    fetch = opener or default_opener
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "codetrials"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    meta_raw = json.loads(
        fetch(f"{_API}/repos/{owner}/{repo}/pulls/{number}", headers).decode("utf-8")
    )
    if not isinstance(meta_raw, dict):
        raise GitHubError("unexpected GitHub response for pull request")
    meta = cast("dict[str, object]", meta_raw)

    diff_headers = dict(headers)
    diff_headers["Accept"] = "application/vnd.github.v3.diff"
    diff_text = fetch(
        f"{_API}/repos/{owner}/{repo}/pulls/{number}", diff_headers
    ).decode("utf-8", errors="replace")

    author = _nested_login(meta.get("user"))
    branch = _nested_ref(meta.get("head"))
    labels = _labels(meta.get("labels"))
    body = _opt(meta.get("body"))
    resolved_agent = agent_name or detect_agent_from_signals(
        author=author, branch=branch, body=body, labels=labels
    ) or (author or "unknown")

    work_item = AgentWorkItem(
        id=f"work-pr{number}-{uuid.uuid4().hex[:8]}",
        source_type="github-pr",
        source_ref=url,
        agent_name=resolved_agent,
        agent_vendor=detect_vendor(resolved_agent),
        created_at=datetime.now(UTC).isoformat(),
        requested_by=author,
        repo_path=f"{owner}/{repo}",
        base_ref=_nested_sha(meta.get("base")),
        head_ref=_nested_sha(meta.get("head")),
        prompt_summary=_opt(meta.get("title")),
    )
    return store.save(
        work_item,
        source_payload={
            "title": _opt(meta.get("title")),
            "body": body,
            "author": author,
            "branch": branch,
            "labels": list(labels),
            "base_sha": work_item.base_ref,
            "head_sha": work_item.head_ref,
            "state": _opt(meta.get("state")),
        },
        diff_text=diff_text,
    )


def _nested_login(value: object) -> str | None:
    if isinstance(value, dict):
        return _opt(cast("dict[str, object]", value).get("login"))
    return None


def _nested_ref(value: object) -> str | None:
    if isinstance(value, dict):
        return _opt(cast("dict[str, object]", value).get("ref"))
    return None


def _nested_sha(value: object) -> str | None:
    if isinstance(value, dict):
        return _opt(cast("dict[str, object]", value).get("sha"))
    return None


def _labels(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    names: list[str] = []
    for entry in cast("list[object]", value):
        if isinstance(entry, dict):
            name = cast("dict[str, object]", entry).get("name")
            if isinstance(name, str):
                names.append(name)
        elif isinstance(entry, str):
            names.append(entry)
    return tuple(names)


def _opt(value: object) -> str | None:
    return None if value is None else str(value)
