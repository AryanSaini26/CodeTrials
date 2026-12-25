"""Deterministic Live GitHub + CI Pilot Bridge benchmark suite (v3.4)."""

from __future__ import annotations

import html
import json
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.change.common import find_forbidden_keys, hash_obj
from codetrials.change.evidence import build_bundle, validate_bundle
from codetrials.change.policy import evaluate_policy
from codetrials.change.proof import build_proof, verify_proof
from codetrials.live.assurance import run_assurance
from codetrials.live.change_adapter import change_record_from_event
from codetrials.live.checks import render_check_preview
from codetrials.live.ci import render_github_actions_workflow, validate_github_actions_workflow
from codetrials.live.comments import render_pr_comment
from codetrials.live.events import normalize_payload
from codetrials.live.scanner import ingest_scanner_artifact
from codetrials.live.webhook import verify_request
from codetrials.risk import scan_and_redact

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "pull-request-clean-approved",
    "pull-request-scanner-warning-review",
    "pull-request-mcp-risk-review",
    "pull-request-adr-critical-block",
    "workflow-run-failed-review",
    "check-run-failed-review",
    "coactive-change-conflict-review",
    "missing-scanner-insufficient-evidence",
    "webhook-signature-invalid",
    "private-data-rejected",
    "fake-claim-rejected",
    "check-preview-source-free",
    "pr-comment-source-free",
    "ci-template-valid",
)

_EXPECTED: dict[str, str] = {
    "pull-request-clean-approved": "approve_with_evidence",
    "pull-request-scanner-warning-review": "require_human_review",
    "pull-request-mcp-risk-review": "require_human_review",
    "pull-request-adr-critical-block": "block_until_fixed",
    "workflow-run-failed-review": "require_human_review",
    "check-run-failed-review": "require_human_review",
    "coactive-change-conflict-review": "require_human_review",
    "missing-scanner-insufficient-evidence": "insufficient_evidence",
    "webhook-signature-invalid": "webhook_invalid",
    "private-data-rejected": "rejected",
    "fake-claim-rejected": "clean",
    "check-preview-source-free": "check_preview_ready",
    "pr-comment-source-free": "pr_comment_preview_ready",
    "ci-template-valid": "ci_template_ready",
}

_BANNED_CLAIMS: tuple[str, ...] = (
    "fortune 500",
    "guaranteed compliance",
    "trusted by",
    "in production at",
    "customer revenue",
)


@dataclass(frozen=True, slots=True)
class LiveBenchmarkCase:
    scenario: str
    matched: bool
    expected: str
    observed: str
    detail: str
    artifact_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": "3.4",
            "scenario": self.scenario,
            "matched": self.matched,
            "expected": self.expected,
            "observed": self.observed,
            "detail": self.detail,
            "artifact_hash": self.artifact_hash,
            "privacy": "source-free deterministic live benchmark result",
        }


def run_live_benchmark(target: str = "all") -> list[LiveBenchmarkCase]:
    """Run one scenario or the full deterministic live benchmark suite."""

    if target == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif target in BENCHMARK_SCENARIOS:
        scenarios = (target,)
    else:
        return []
    cases = [_run_scenario(scenario) for scenario in scenarios]
    _assert_source_free({"cases": [case.to_dict() for case in cases]},
                        source="live-benchmark-results.json")
    return cases


def benchmark_run_payload(cases: list[LiveBenchmarkCase]) -> dict[str, object]:
    matched = sum(1 for case in cases if case.matched)
    payload: dict[str, object] = {
        "schema_version": "3.4",
        "state": "live_benchmark_passed" if matched == len(cases) else "live_benchmark_failed",
        "generated_at": datetime.now(UTC).isoformat(),
        "scenario_count": len(cases),
        "matched_count": matched,
        "cases": [case.to_dict() for case in cases],
        "label": "local_demo",
        "privacy": "source-free live benchmark run; synthetic buckets and hashes only",
        "reason_codes": ["LIVE_BENCHMARK_SUITE_READY"],
    }
    _assert_source_free(payload, source="live-benchmark-results.json")
    return payload


def write_benchmark_run(out: Path, cases: list[LiveBenchmarkCase]) -> Path:
    """Write benchmark results to a JSON file or managed output directory."""

    payload = benchmark_run_payload(cases)
    target = out if out.suffix == ".json" else out / "live-benchmark-results.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def load_benchmark_run(path: Path) -> list[LiveBenchmarkCase]:
    raw: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: live benchmark result must be a JSON object")
    payload = cast("dict[str, object]", raw)
    cases = payload.get("cases", [])
    if not isinstance(cases, list):
        raise ValueError(f"{path}: live benchmark cases must be a list")
    raw_cases = cast("list[object]", cases)
    return [_case_from_dict(cast("dict[str, object]", item)) for item in raw_cases
            if isinstance(item, dict)]


def benchmark_report_html(cases: list[LiveBenchmarkCase]) -> str:
    matched = sum(1 for case in cases if case.matched)
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(case.scenario)}</td>"
        f"<td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{html.escape(case.expected)}</td>"
        f"<td>{html.escape(case.observed)}</td>"
        f"<td>{html.escape(case.detail)}</td>"
        f"<td><code>{html.escape(case.artifact_hash)}</code></td>"
        "</tr>"
        for case in cases
    ) or "<tr><td colspan='6'>No cases.</td></tr>"
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials live benchmark</title></head><body>"
        "<h1>CodeTrials live benchmark suite</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched. Synthetic/local demo data only.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Expected</th><th>Observed</th>"
        f"<th>Detail</th><th>Artifact hash</th></tr>{rows}</table>"
        "<p><em>Source-free: hashes, categories, buckets, decisions, proof status, "
        "and template validity only. No live network calls.</em></p>"
        "</body></html>\n"
    )
    _assert_public_text(document, source="live-benchmark.html")
    return document


def _run_scenario(scenario: str) -> LiveBenchmarkCase:
    if scenario == "pull-request-clean-approved":
        return _recommendation_case(
            scenario,
            _run_live_assurance(_event("pull_request"), _scanner()),
        )
    if scenario == "pull-request-scanner-warning-review":
        return _recommendation_case(
            scenario,
            _run_live_assurance(
                _event("pull_request"),
                _scanner(status="warning", severity="medium"),
            ),
        )
    if scenario == "pull-request-mcp-risk-review":
        return _recommendation_case(
            scenario,
            _policy_projection(
                _event("pull_request"),
                context_overrides={"mcp_posture_bucket": "high"},
            ),
        )
    if scenario == "pull-request-adr-critical-block":
        return _recommendation_case(
            scenario,
            _policy_projection(
                _event("pull_request"),
                context_overrides={"adr_detection_bucket": "critical"},
            ),
        )
    if scenario == "workflow-run-failed-review":
        return _recommendation_case(
            scenario,
            _run_live_assurance(_event("workflow_run", conclusion="failure"), _scanner()),
        )
    if scenario == "check-run-failed-review":
        return _recommendation_case(
            scenario,
            _run_live_assurance(_event("check_run", conclusion="failure"), _scanner()),
        )
    if scenario == "coactive-change-conflict-review":
        return _recommendation_case(
            scenario,
            _policy_projection(
                _event("pull_request"),
                conflict_overrides={"overall_conflict_risk_bucket": "high"},
            ),
        )
    if scenario == "missing-scanner-insufficient-evidence":
        return _recommendation_case(scenario, _run_live_assurance(_event("pull_request"), None))
    if scenario == "webhook-signature-invalid":
        result = verify_request(
            headers={
                "X-GitHub-Event": "pull_request",
                "X-GitHub-Delivery": "live-benchmark-delivery",
                "X-Hub-Signature-256": "sha256=bad",
            },
            body=b'{"action":"opened"}',
            secret="synthetic-fixture-secret",
        )
        observed = str(result["state"])
        return _case(scenario, observed, detail=f"signature={result['signature_status']}",
                     artifact=result)
    if scenario == "private-data-rejected":
        observed = "accepted"
        try:
            normalize_payload(
                {"action": "opened", "raw_diff": "synthetic private diff"},
                event="pull_request",
                delivery_id="private-data",
                source="live-benchmark-private-data",
            )
        except ValueError:
            observed = "rejected"
        return _case(scenario, observed, detail="raw private payload fields rejected")
    if scenario == "fake-claim-rejected":
        text = benchmark_report_html([
            LiveBenchmarkCase(
                scenario="claim-probe",
                matched=True,
                expected="clean",
                observed="clean",
                detail="synthetic/local labels only",
                artifact_hash=hash_obj("claim-probe"),
            )
        ])
        observed = "clean" if not any(claim in text.lower() for claim in _BANNED_CLAIMS) else "leak"
        return _case(scenario, observed, detail="no fake production/customer/compliance claims")
    if scenario == "check-preview-source-free":
        assurance = _run_live_assurance(_event("pull_request"), _scanner())
        preview = render_check_preview(assurance)
        observed = str(preview["state"])
        return _case(scenario, observed, detail="check preview redaction clean", artifact=preview)
    if scenario == "pr-comment-source-free":
        assurance = _run_live_assurance(_event("pull_request"), _scanner())
        markdown = render_pr_comment(assurance)
        observed = "pr_comment_preview_ready"
        return _case(
            scenario,
            observed,
            detail="PR comment redaction clean",
            artifact={"markdown": markdown},
        )
    if scenario == "ci-template-valid":
        workflow = render_github_actions_workflow("strict-gate")
        validation = validate_github_actions_workflow(workflow)
        observed = str(validation["state"])
        return _case(
            scenario,
            observed,
            detail="strict-gate workflow validates",
            artifact=validation,
        )
    return LiveBenchmarkCase(
        scenario,
        False,
        "known",
        "unknown",
        "unknown scenario",
        hash_obj(scenario),
    )


def _recommendation_case(scenario: str, assurance: dict[str, object]) -> LiveBenchmarkCase:
    return _case(
        scenario,
        str(assurance["recommendation"]),
        detail=f"decision={assurance['decision_state']}; proof={assurance.get('proof_valid')}",
        artifact=assurance,
    )


def _case(
    scenario: str,
    observed: str,
    *,
    detail: str,
    artifact: object | None = None,
) -> LiveBenchmarkCase:
    expected = _EXPECTED[scenario]
    payload = artifact if artifact is not None else {"scenario": scenario, "observed": observed}
    _assert_source_free({"artifact": payload}, source=f"{scenario}.json")
    return LiveBenchmarkCase(
        scenario=scenario,
        matched=observed == expected,
        expected=expected,
        observed=observed,
        detail=detail,
        artifact_hash=hash_obj(payload),
    )


def _event(event: str, *, conclusion: str = "success") -> dict[str, object]:
    payload: dict[str, object] = {
        "action": "opened",
        "changed_files": 2,
        "installation": {"id": 1001},
        "pull_request": {"id": 3003},
        "repository": {"id": 2002, "private": True},
        "sender": {"type": "Bot"},
        "agent_authored": True,
    }
    if event in {"workflow_run", "check_run", "check_suite"}:
        payload["conclusion"] = conclusion
        payload["status"] = conclusion
    return normalize_payload(
        payload,
        event=event,
        delivery_id=f"live-benchmark-{event}-{conclusion}",
        source="live-benchmark-event",
    )


def _scanner(status: str = "passed", severity: str = "none") -> dict[str, object]:
    return {
        "scanners": [
            {
                "scanner": "semgrep",
                "status": status,
                "issue_count": 0 if status == "passed" else 1,
                "highest_severity": severity,
                "freshness": "fresh",
                "scope": "full",
                "blocking": "advisory",
            }
        ]
    }


def _run_live_assurance(
    event: dict[str, object],
    scanner: dict[str, object] | None,
) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix="codetrials-live-benchmark-") as tmp:
        tmpdir = Path(tmp)
        event_path = tmpdir / "event.json"
        event_path.write_text(json.dumps(event, sort_keys=True), encoding="utf-8")
        scanner_path: Path | None = None
        if scanner is not None:
            scanner_path = tmpdir / "scanner.json"
            scanner_path.write_text(json.dumps(scanner, sort_keys=True), encoding="utf-8")
        return run_assurance(event_path=event_path, scanner_path=scanner_path)


def _policy_projection(
    event: dict[str, object],
    *,
    context_overrides: dict[str, object] | None = None,
    conflict_overrides: dict[str, object] | None = None,
) -> dict[str, object]:
    record = change_record_from_event(event)
    scanner = ingest_scanner_artifact(_scanner())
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
    context.update(context_overrides or {})
    conflicts: dict[str, object] = {
        "schema_version": "3.4",
        "state": "change_requires_review",
        "overall_conflict_risk_bucket": "low",
        "conflict_count_bucket": "none",
        "linked_artifact_hashes": [hash_obj(event)],
        "reason_codes": ["CHANGE_CONFLICT_RISK_READY"],
    }
    conflicts.update(conflict_overrides or {})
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
        raise ValueError(f"benchmark evidence bundle invalid: {validation}")
    artifacts["change-evidence-bundle.json"] = bundle
    proof = build_proof(artifacts)
    result: dict[str, object] = {
        "schema_version": "3.4",
        "state": "assurance_run_ready",
        "label": "local_demo",
        "recommendation": policy["recommendation"],
        "decision_state": policy["decision_state"],
        "confidence_bucket": policy["confidence_bucket"],
        "event_hash": hash_obj(event),
        "artifact_hashes": {name: hash_obj(value) for name, value in artifacts.items()},
        "warnings": [],
        "reason_codes": [
            "LIVE_BENCHMARK_POLICY_PROJECTION",
            *cast("list[str]", policy["reason_codes"]),
        ],
        "proof_valid": verify_proof(proof),
        "privacy": "source-free live benchmark projection",
    }
    _assert_source_free(result, source="live-benchmark-policy-projection.json")
    return result


def _case_from_dict(data: dict[str, object]) -> LiveBenchmarkCase:
    return LiveBenchmarkCase(
        scenario=str(data.get("scenario", "unknown")),
        matched=bool(data.get("matched")),
        expected=str(data.get("expected", "unknown")),
        observed=str(data.get("observed", "unknown")),
        detail=str(data.get("detail", "")),
        artifact_hash=str(data.get("artifact_hash", "")),
    )


def _assert_source_free(payload: object, *, source: str) -> None:
    if isinstance(payload, dict):
        forbidden = find_forbidden_keys(cast("dict[str, object]", payload))
        if forbidden:
            raise ValueError(f"{source}: forbidden private fields: {', '.join(sorted(forbidden))}")
    _assert_public_text(json.dumps(payload, sort_keys=True), source=source)


def _assert_public_text(text: str, *, source: str) -> None:
    if scan_and_redact(text, source).matches:
        raise ValueError(f"{source}: secret-like values are not allowed")
    lowered = text.lower()
    leaked = [claim for claim in _BANNED_CLAIMS if claim in lowered]
    if leaked:
        raise ValueError(f"{source}: fake/private claim leaked: {', '.join(leaked)}")
