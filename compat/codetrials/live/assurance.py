"""Live assurance runner that reuses v3.3 Agentic Change Assurance modules."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.change.evidence import build_bundle, validate_bundle
from codetrials.change.policy import evaluate_policy, explain_policy
from codetrials.change.proof import build_proof, verify_proof
from codetrials.live.change_adapter import change_record_from_event, load_normalized_event
from codetrials.live.scanner import (
    ingest_scanner_artifact,
    load_scanner_artifact,
    missing_scanner_evidence,
)
from codetrials.risk import scan_and_redact


def run_assurance(
    *,
    event_path: Path,
    scanner_path: Path | None = None,
) -> dict[str, object]:
    event = load_normalized_event(event_path)
    record = change_record_from_event(event)
    scanner = (
        ingest_scanner_artifact(load_scanner_artifact(scanner_path))
        if scanner_path is not None
        else missing_scanner_evidence()
    )
    context = _live_context(event)
    conflicts = _live_conflicts(event)
    policy = evaluate_policy(record, scanner, context, conflicts)
    artifacts: dict[str, object] = {
        "change-record.json": record,
        "scanner-evidence.json": scanner,
        "agentic-context.json": context,
        "coactive-change-risk.json": conflicts,
        "change-policy-decision.json": policy,
    }
    bundle = build_bundle(artifacts)
    validation = validate_bundle(bundle)
    if not validation["valid"]:
        raise ValueError(f"live assurance evidence bundle invalid: {validation}")
    artifacts["change-evidence-bundle.json"] = bundle
    proof = build_proof(artifacts)
    proof_dict = proof.to_dict()
    result: dict[str, object] = {
        "schema_version": "3.4",
        "state": "assurance_run_ready",
        "label": "pilot_candidate",
        "recommendation": policy["recommendation"],
        "decision_state": policy["decision_state"],
        "confidence_bucket": policy["confidence_bucket"],
        "event_hash": hash_obj(event),
        "artifact_hashes": {
            "change_record": hash_obj(record),
            "scanner_evidence": hash_obj(scanner),
            "agentic_context": hash_obj(context),
            "coactive_change_risk": hash_obj(conflicts),
            "policy_decision": hash_obj(policy),
            "evidence_bundle": hash_obj(bundle),
            "proof": hash_obj(proof_dict),
        },
        "warnings": _warnings(scanner, context),
        "reason_codes": ["LIVE_ASSURANCE_RUN_READY", *cast("list[str]", policy["reason_codes"])],
        "artifacts": {
            "change-record.json": record,
            "scanner-evidence.json": scanner,
            "agentic-context.json": context,
            "coactive-change-risk.json": conflicts,
            "change-policy-decision.json": policy,
            "change-evidence-bundle.json": bundle,
            "change-assurance-proof.json": proof_dict,
        },
        "proof_valid": verify_proof(proof),
        "privacy": (
            "source-free live assurance; hashes, categories, buckets, decisions, proofs only"
        ),
    }
    _assert_source_free(result, source="assurance-run.json")
    return result


def explain_assurance(result: dict[str, object]) -> str:
    policy = cast("dict[str, object]", cast("dict[str, object]", result.get("artifacts", {})).get(
        "change-policy-decision.json", {}))
    warnings = ", ".join(str(w) for w in cast("list[object]", result.get("warnings", [])))
    return (
        f"Live assurance recommendation: {result.get('recommendation', 'unknown')} "
        f"({result.get('decision_state', 'unknown')}); confidence "
        f"{result.get('confidence_bucket', 'unknown')}. "
        f"Warnings: {warnings or 'none'}. "
        f"{explain_policy(policy)}"
    )


def write_assurance(path: Path, result: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _live_context(event: dict[str, object]) -> dict[str, object]:
    context: dict[str, object] = {
        "schema_version": "3.4",
        "state": "change_requires_review",
        "linked_area_count": 1,
        "source_system_category": "github",
        "mcp_posture_bucket": "low",
        "gateway_decision_bucket": "allow",
        "adr_detection_bucket": "none",
        "trust_gap_bucket": "none",
        "linked_artifact_hashes": [hash_obj(event)],
        "reason_codes": ["CHANGE_CONTEXT_LINKED"],
    }
    _assert_source_free(context, source="agentic-context.json")
    return context


def _live_conflicts(event: dict[str, object]) -> dict[str, object]:
    risk = "medium" if event.get("event_category") == "push" else "low"
    conflicts: dict[str, object] = {
        "schema_version": "3.4",
        "state": "change_requires_review",
        "overall_conflict_risk_bucket": risk,
        "conflict_count_bucket": "none",
        "linked_artifact_hashes": [hash_obj(event)],
        "reason_codes": ["CHANGE_CONFLICT_RISK_READY"],
    }
    _assert_source_free(conflicts, source="coactive-change-risk.json")
    return conflicts


def _warnings(scanner: dict[str, object], context: dict[str, object]) -> list[str]:
    warnings: list[str] = []
    if scanner.get("missing"):
        warnings.append("scanner evidence missing")
    if int(str(context.get("linked_area_count", 0))) <= 0:
        warnings.append("agentic context missing")
    return warnings


def _assert_source_free(payload: Mapping[str, object], *, source: str) -> None:
    forbidden = find_forbidden_keys(payload)
    if forbidden:
        raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    text = json.dumps(payload, sort_keys=True)
    redacted = scan_and_redact(text, source)
    if redacted.matches:
        raise ValueError(f"{source}: output contains secret-like values")
