"""GitHub check preview and confirm-gated publisher scaffolds for live assurance."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.risk import scan_and_redact

Transport = Callable[[dict[str, object]], dict[str, object]]

CONCLUSION_BY_RECOMMENDATION: dict[str, str] = {
    "approve_with_evidence": "success",
    "require_human_review": "neutral",
    "block_until_fixed": "failure",
    "insufficient_evidence": "neutral",
}


def load_assurance(path: Path) -> dict[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: invalid JSON: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"{path}: assurance run must be a JSON object")
    return cast("dict[str, object]", value)


def render_check_preview(assurance: dict[str, object]) -> dict[str, object]:
    recommendation = str(assurance.get("recommendation", "insufficient_evidence"))
    conclusion = CONCLUSION_BY_RECOMMENDATION.get(recommendation, "neutral")
    artifact_hashes = cast("dict[str, object]", assurance.get("artifact_hashes", {}))
    preview: dict[str, object] = {
        "schema_version": "3.4",
        "state": "check_preview_ready",
        "name": "CodeTrials Agentic Change Assurance",
        "head_sha_hash": str(assurance.get("event_hash", hash_obj(assurance))),
        "conclusion": conclusion,
        "title": _title(recommendation),
        "summary": (
            f"Recommendation: {recommendation}. "
            f"Decision: {assurance.get('decision_state', 'unknown')}."
        ),
        "text": (
            "Source-free assurance preview. Contains hashes, buckets, reason codes, "
            "recommendations, and proof status only."
        ),
        "recommendation": recommendation,
        "reason_codes": list(cast("list[object]", assurance.get("reason_codes", []))),
        "proof_status": "valid" if assurance.get("proof_valid") is True else "unknown",
        "artifact_hashes": artifact_hashes,
        "label": "pilot_candidate",
    }
    _assert_source_free(preview, source="live-check-preview.json")
    return preview


def publish_check(
    assurance: dict[str, object],
    *,
    dry_run: bool = True,
    confirm: bool = False,
    transport: Transport | None = None,
) -> dict[str, object]:
    preview = render_check_preview(assurance)
    if dry_run:
        return _publish_result("check_publish_dry_run_ready", preview, called=False)
    if not confirm:
        return _publish_result("check_publish_confirm_required", preview, called=False)
    if transport is None:
        return _publish_result("check_publish_confirm_required", preview, called=False)
    response = transport(preview)
    result = _publish_result("check_published", preview, called=True)
    result["transport_hash"] = hash_obj(response)
    _assert_source_free(result, source="live-check-publish.json")
    return result


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _title(recommendation: str) -> str:
    return {
        "approve_with_evidence": "CodeTrials approved with evidence",
        "require_human_review": "CodeTrials requires human review",
        "block_until_fixed": "CodeTrials blocked until fixed",
        "insufficient_evidence": "CodeTrials has insufficient evidence",
    }.get(recommendation, "CodeTrials requires review")


def _publish_result(state: str, preview: dict[str, object], *, called: bool) -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": "3.4",
        "state": state,
        "external_call_attempted": called,
        "preview_hash": hash_obj(preview),
        "recommendation": preview["recommendation"],
        "reason_codes": [_reason_for_state(state)],
        "label": "pilot_candidate",
    }
    _assert_source_free(result, source="live-check-publish.json")
    return result


def _reason_for_state(state: str) -> str:
    return {
        "check_publish_dry_run_ready": "LIVE_CHECK_PUBLISH_DRY_RUN_READY",
        "check_publish_confirm_required": "LIVE_CHECK_PUBLISH_CONFIRM_REQUIRED",
        "check_published": "LIVE_CHECK_PUBLISHED",
    }.get(state, "LIVE_CHECK_PREVIEW_READY")


def _assert_source_free(payload: Mapping[str, object], *, source: str) -> None:
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    text = json.dumps(payload, sort_keys=True)
    redacted = scan_and_redact(text, source)
    if redacted.matches:
        raise ValueError(f"{source}: output contains secret-like values")
