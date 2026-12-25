"""GitHub-native sensor artifacts (Phase 19).

Renders PR comments, issue comments, and check-run JSON from the latest sensor state. Pass/warn/fail
is derived from the worst downstream feed disposition and proof validity. Public-safe: categories,
buckets, counts, and reason codes only.
"""

from __future__ import annotations

from typing import cast

COMMENT_MARKER = "<!-- codetrials-sensor -->"

_STATE_EMOJI: dict[str, str] = {"pass": "✅", "warn": "⚠️", "fail": "❌"}


def _conclusion(summary: dict[str, object]) -> str:
    disposition = str(summary.get("worst_disposition", "unknown"))
    proof_valid = summary.get("proof_valid")
    if proof_valid is False or disposition == "critical":
        return "fail"
    if disposition in ("suspicious", "unknown"):
        return "warn"
    return "pass"


def build_summary(
    *, event_count: int, rejected: int, store_entries: int, worst_disposition: str,
    proof_valid: bool | None,
) -> dict[str, object]:
    summary: dict[str, object] = {
        "event_count": event_count,
        "rejected": rejected,
        "store_entries": store_entries,
        "worst_disposition": worst_disposition,
        "proof_valid": proof_valid,
    }
    summary["conclusion"] = _conclusion(summary)
    return summary


def render_pr_comment(summary: dict[str, object]) -> str:
    conclusion = str(summary.get("conclusion", "warn"))
    emoji = _STATE_EMOJI.get(conclusion, "⚠️")
    return (
        f"{COMMENT_MARKER}\n"
        f"## {emoji} CodeTrials sensor telemetry\n\n"
        f"- Events captured: **{summary.get('event_count', 0)}**\n"
        f"- Privacy-rejected: **{summary.get('rejected', 0)}**\n"
        f"- Event store entries: **{summary.get('store_entries', 0)}**\n"
        f"- Worst feed disposition: **{summary.get('worst_disposition', 'unknown')}**\n"
        f"- Proof valid: **{summary.get('proof_valid')}**\n\n"
        "_Source-free telemetry: categories, buckets, and hashes only._\n"
    )


def render_issue_comment(summary: dict[str, object]) -> str:
    return render_pr_comment(summary).replace(
        "## ", "### ").replace("sensor telemetry", "sensor telemetry summary")


def render_check_run(summary: dict[str, object]) -> dict[str, object]:
    conclusion = str(summary.get("conclusion", "warn"))
    mapped = {"pass": "success", "warn": "neutral", "fail": "failure"}[conclusion]
    return {
        "name": "CodeTrials Sensor",
        "status": "completed",
        "conclusion": mapped,
        "output": {
            "title": f"Sensor telemetry: {conclusion}",
            "summary": (
                f"{summary.get('event_count', 0)} event(s), "
                f"{summary.get('rejected', 0)} privacy-rejected, "
                f"worst disposition {summary.get('worst_disposition', 'unknown')}, "
                f"proof valid {summary.get('proof_valid')}."),
        },
        "reason_code": (
            "SENSOR_FEED_READY" if conclusion != "fail" else "SENSOR_EVENT_STORE_INVALID"),
    }


def summary_from_artifacts(artifacts: dict[str, object], *, proof_valid: bool | None) -> dict[
        str, object]:
    def count(name: str) -> int:
        value = artifacts.get(name)
        if isinstance(value, dict):
            entry = cast("dict[str, object]", value).get("event_count")
            return entry if isinstance(entry, int) else 0
        return 0

    privacy = artifacts.get("privacy-check.json")
    rejected = 0
    if isinstance(privacy, dict):
        value = cast("dict[str, object]", privacy).get("rejected_count")
        rejected = value if isinstance(value, int) else 0
    store = artifacts.get("sensor-event-store.jsonl")
    entries = len([line for line in store.splitlines() if line.strip()]) if isinstance(
        store, str) else 0
    worst = "clean"
    for feed_name in ("gateway-sensor-feed.json", "adr-sensor-feed.json", "trust-sensor-feed.json"):
        feed = artifacts.get(feed_name)
        if isinstance(feed, dict):
            disposition = str(cast("dict[str, object]", feed).get("disposition", "clean"))
            if disposition == "critical":
                worst = "critical"
            elif disposition == "suspicious" and worst != "critical":
                worst = "suspicious"
    total = sum(count(name) for name in (
        "github-events.json", "mcp-events.json", "ci-events.json", "local-agent-events.json"))
    return build_summary(
        event_count=total, rejected=rejected, store_entries=entries,
        worst_disposition=worst, proof_valid=proof_valid)
