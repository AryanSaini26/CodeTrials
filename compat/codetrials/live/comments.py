"""GitHub PR comment preview and confirm-gated publisher scaffolds for live assurance."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.risk import scan_and_redact

Transport = Callable[[str], dict[str, object]]


def render_pr_comment(assurance: dict[str, object]) -> str:
    recommendation = str(assurance.get("recommendation", "insufficient_evidence"))
    artifacts = cast("dict[str, object]", assurance.get("artifact_hashes", {}))
    warnings = ", ".join(str(w) for w in cast("list[object]", assurance.get("warnings", [])))
    lines = [
        "## CodeTrials Agentic Change Assurance",
        "",
        f"Recommendation: `{recommendation}`",
        "",
        "### Why",
        f"- Decision state: `{assurance.get('decision_state', 'unknown')}`",
        f"- Confidence: `{assurance.get('confidence_bucket', 'unknown')}`",
        f"- Warnings: {warnings or 'none'}",
        "",
        "### Scanner evidence",
        f"- Scanner evidence hash: `{artifacts.get('scanner_evidence', 'unknown')}`",
        "",
        "### Agent/tool/MCP context",
        f"- Context hash: `{artifacts.get('agentic_context', 'unknown')}`",
        "",
        "### Co-active change risk",
        f"- Conflict risk hash: `{artifacts.get('coactive_change_risk', 'unknown')}`",
        "",
        "### Proof status",
        f"- Proof: `{'valid' if assurance.get('proof_valid') is True else 'unknown'}`",
        f"- Proof hash: `{artifacts.get('proof', 'unknown')}`",
        "",
        "### Privacy note",
        "Source-free: hashes, categories, buckets, recommendations, and proof status only.",
        "",
        "### Limitations",
        "- CodeTrials records scanner status; it does not replace scanners or code review.",
        "- Live publishing is dry-run by default and confirm-gated.",
        "",
        "### Next action",
        f"- Follow the `{recommendation}` recommendation.",
        "",
    ]
    text = "\n".join(lines)
    _assert_comment_safe(text)
    return text


def publish_pr_comment(
    assurance: dict[str, object],
    *,
    dry_run: bool = True,
    confirm: bool = False,
    transport: Transport | None = None,
) -> dict[str, object]:
    comment = render_pr_comment(assurance)
    if dry_run:
        return _publish_result("pr_comment_publish_dry_run_ready", comment, called=False)
    if not confirm:
        return _publish_result("pr_comment_publish_confirm_required", comment, called=False)
    if transport is None:
        return _publish_result("pr_comment_publish_confirm_required", comment, called=False)
    response = transport(comment)
    result = _publish_result("pr_comment_published", comment, called=True)
    result["transport_hash"] = hash_obj(response)
    _assert_result_safe(result)
    return result


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _publish_result(state: str, comment: str, *, called: bool) -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": "3.4",
        "state": state,
        "external_call_attempted": called,
        "comment_hash": hash_obj(comment),
        "reason_codes": [_reason_for_state(state)],
        "label": "pilot_candidate",
    }
    _assert_result_safe(result)
    return result


def _reason_for_state(state: str) -> str:
    return {
        "pr_comment_publish_dry_run_ready": "LIVE_PR_COMMENT_PUBLISH_DRY_RUN_READY",
        "pr_comment_publish_confirm_required": "LIVE_PR_COMMENT_PUBLISH_CONFIRM_REQUIRED",
        "pr_comment_published": "LIVE_PR_COMMENT_PUBLISHED",
    }.get(state, "LIVE_PR_COMMENT_PREVIEW_READY")


def _assert_comment_safe(text: str) -> None:
    redacted = scan_and_redact(text, "live-pr-comment-preview.md")
    if redacted.matches:
        raise ValueError("PR comment contains secret-like values")
    forbidden = find_forbidden_keys({"comment_markdown_hash": hash_obj(text)})
    if forbidden:
        raise ValueError(f"PR comment contains forbidden fields: {', '.join(sorted(forbidden))}")


def _assert_result_safe(payload: dict[str, object]) -> None:
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"PR comment publish result contains forbidden fields: {forbidden}")
    redacted = scan_and_redact(json.dumps(payload, sort_keys=True), "live-pr-comment-publish.json")
    if redacted.matches:
        raise ValueError("PR comment publish result contains secret-like values")
