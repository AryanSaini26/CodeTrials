"""GitHub event ingestion and normalization (v2.3).

Ingests GitHub-like webhook events from a fixture (or a real adapter that produces the same shape)
and normalizes them into **public-safe** records: buckets, hashes, categories, and derived signals
only. Raw PR/issue/comment titles and bodies, file paths, real logins, and emails are never stored —
they are hashed or reduced to categories. Public-safe by construction.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.enterprise.common import make_id, sha

SUPPORTED_EVENT_TYPES: tuple[str, ...] = (
    "pull_request",
    "check_suite",
    "check_run",
    "issue_comment",
    "workflow_run",
    "repository",
    "installation",
    "member",
)

# Bot login suffixes / markers used to classify actor type (detection deepens in Batch 7).
_BOT_MARKERS: tuple[str, ...] = ("[bot]", "-bot", "bot-", "dependabot", "github-actions")


def classify_actor(login: str, declared: str) -> str:
    if declared.lower() == "bot":
        return "bot"
    lowered = login.lower()
    if any(marker in lowered for marker in _BOT_MARKERS):
        return "bot"
    if declared.lower() in {"user", "organization"}:
        return "user"
    return "unknown"


def _repo_bucket(private: object) -> str:
    if private is True:
        return "internal"
    if private is False:
        return "public"
    return "unknown"


def _label_categories(labels: object) -> list[str]:
    """Reduce PR/issue labels to a small safe category set (never raw label text beyond a map)."""
    categories: list[str] = []
    if isinstance(labels, list):
        for entry in cast("list[object]", labels):
            name = ""
            if isinstance(entry, dict):
                name = str(cast("dict[str, object]", entry).get("name", ""))
            elif isinstance(entry, str):
                name = entry
            lowered = name.lower()
            if "ai" in lowered or "agent" in lowered or "copilot" in lowered:
                categories.append("ai_generated")
            elif "depend" in lowered or "security" in lowered:
                categories.append("dependency")
            elif lowered:
                categories.append("other")
    # dedupe, stable order
    seen: list[str] = []
    for category in categories:
        if category not in seen:
            seen.append(category)
    return seen


def normalize_event(raw: dict[str, object]) -> dict[str, object]:
    """Normalize a single raw GitHub event into a public-safe record."""
    event_type = str(raw.get("type", "unknown"))
    action = str(raw.get("action", ""))
    sender = cast("dict[str, object]", raw.get("sender", {}) or {})
    sender_login = str(sender.get("login", ""))
    sender_declared = str(sender.get("type", ""))
    repo = cast("dict[str, object]", raw.get("repo", {}) or {})
    repo_full = str(repo.get("full_name", ""))

    record: dict[str, object] = {
        "event_type": event_type if event_type in SUPPORTED_EVENT_TYPES else "unknown",
        "action": action,
        "actor_hash": sha(sender_login) if sender_login else "",
        "actor_type": classify_actor(sender_login, sender_declared),
        "repo_bucket": _repo_bucket(repo.get("private")),
        "repo_hash": sha(repo_full) if repo_full else "",
        "label_categories": [],
        "conclusion": "",
        "check_name_bucket": "",
    }

    if event_type == "pull_request":
        pr = cast("dict[str, object]", raw.get("pull_request", {}) or {})
        author = cast("dict[str, object]", pr.get("user", {}) or {})
        record["author_hash"] = sha(str(author.get("login", "")))
        record["author_type"] = classify_actor(str(author.get("login", "")),
                                                str(author.get("type", "")))
        record["label_categories"] = _label_categories(pr.get("labels"))
        record["branch_hash"] = sha(str(cast("dict[str, object]",
                                            pr.get("head", {}) or {}).get("ref", "")))
        record["changed_files_bucket"] = _files_bucket(pr.get("changed_files"))
    elif event_type in {"check_suite", "check_run"}:
        payload = cast("dict[str, object]",
                       raw.get(event_type, {}) or {})
        record["conclusion"] = str(payload.get("conclusion", "unknown"))
        record["check_name_bucket"] = _check_name_bucket(str(payload.get("name", "")))
    elif event_type == "workflow_run":
        run = cast("dict[str, object]", raw.get("workflow_run", {}) or {})
        record["conclusion"] = str(run.get("conclusion", "unknown"))
        record["workflow_bucket"] = _check_name_bucket(str(run.get("name", "")))
    elif event_type == "issue_comment":
        issue = cast("dict[str, object]", raw.get("issue", {}) or {})
        record["on_pull_request"] = "pull_request" in issue
    elif event_type == "installation":
        installation = cast("dict[str, object]", raw.get("installation", {}) or {})
        record["repository_selection"] = str(installation.get("repository_selection", "unknown"))
    return record


def _files_bucket(count: object) -> str:
    if not isinstance(count, int) or isinstance(count, bool):
        return "unknown"
    if count == 0:
        return "none"
    if count <= 3:
        return "small"
    if count <= 20:
        return "medium"
    return "large"


def _check_name_bucket(name: str) -> str:
    lowered = name.lower()
    if "codetrials" in lowered or "gateway" in lowered:
        return "codetrials"
    if "deploy" in lowered or "release" in lowered:
        return "deployment"
    if "test" in lowered or "ci" in lowered or "build" in lowered:
        return "ci"
    return "other" if lowered else "unknown"


def ingest_events(fixture: dict[str, object]) -> dict[str, object]:
    """Ingest a fixture of GitHub events; return a public-safe ingestion record."""
    events = fixture.get("events")
    raw_events = cast("list[object]", events) if isinstance(events, list) else []
    normalized = [normalize_event(cast("dict[str, object]", e))
                  for e in raw_events if isinstance(e, dict)]
    counts: dict[str, int] = {}
    for record in normalized:
        key = str(record["event_type"])
        counts[key] = counts.get(key, 0) + 1
    return {
        "ingest_id": make_id("ctghing", [sorted(counts.items()), len(normalized)]),
        "event_count": len(normalized),
        "type_counts": counts,
        "events": normalized,
    }


def normalize_ingested(ingested: dict[str, object]) -> dict[str, object]:
    """Return the normalized-events projection of an ingestion record (public-safe)."""
    events = cast("list[object]", ingested.get("events", []))
    normalized: list[dict[str, object]] = [
        cast("dict[str, object]", e) for e in events if isinstance(e, dict)]
    bot_events = sum(1 for e in normalized if e.get("actor_type") == "bot")
    return {
        "normalize_id": make_id("ctghnorm", [ingested.get("ingest_id", ""), len(normalized)]),
        "event_count": len(normalized),
        "bot_event_count": bot_events,
        "events": normalized,
    }


def build_report(ingested: dict[str, object]) -> str:
    """Render a public-safe HTML report of GitHub activity (buckets and counts only)."""
    counts = cast("dict[str, object]", ingested.get("type_counts", {}))
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in sorted(counts.items()))
    total = html.escape(str(ingested.get("event_count", 0)))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials — GitHub activity</title></head><body>"
        "<h1>GitHub activity (public-safe)</h1>"
        f"<p>Total events: {total}</p>"
        "<table border='1' cellpadding='6'><tr><th>Event type</th><th>Count</th></tr>"
        f"{rows}</table>"
        "<p><em>Buckets, hashes, and categories only — no PR/issue text, paths, names, or "
        "emails.</em></p></body></html>\n"
    )
