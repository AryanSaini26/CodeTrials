"""v4.4 readiness — Continuous Agent Assurance Signals + Trust Event Exchange.

Separates technical readiness from human commercial proof. Technical checks cover the signals
package, CLI, event/SET model, transmitter/streams, delivery, receiver, impact, composition,
conformance, proof, API, SDKs, verifier, and frontend. Human commercial milestones (vendor and
interviews, qualified vendor/enterprise, signed scope, paid invoice, pilot started/completed, annual
decision, reference permission) are warnings until explicit observed evidence is recorded, and no
technical pass converts them. ``commercially_proven`` needs validated human evidence.
"""

from __future__ import annotations

import html
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import cast

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v4.4-continuous-assurance-signals-readiness"

_COMMERCIAL_MILESTONES: tuple[str, ...] = (
    "ten_qualified_vendor_interviews", "ten_qualified_enterprise_interviews", "qualified_vendor",
    "qualified_enterprise", "signed_scope", "paid_invoice", "pilot_started", "pilot_completed",
    "annual_purchase_decision", "reference_permission")


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name or "(human)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = (repo_root / relative).exists()
    return ReadinessCheck(f"technical: {name}", "ok" if ok else "fail",
                          f"{relative} present" if ok else f"{relative} missing")


def _contains_check(
    repo_root: Path, name: str, relative: str, needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [n for n in needles if n not in text]
    ok = path.is_file() and not missing
    detail = (f"{relative} contains required markers" if ok
              else (f"{relative} missing {', '.join(missing)}" if path.is_file()
                    else f"{relative} missing"))
    return ReadinessCheck(f"technical: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"technical: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"technical: {name}", "ok", detail)


_MODULES: tuple[str, ...] = (
    "__init__.py", "api.py", "commercial.py", "composition.py", "config.py", "conformance.py",
    "delivery.py", "demo.py", "generator.py", "impact.py", "privacy.py", "proof.py", "reasons.py",
    "receiver.py", "storage.py", "subjects.py")

_SUBMODULES: tuple[str, ...] = (
    "events/model.py", "events/registry.py", "set/token.py", "transmitter/metadata.py",
    "transmitter/streams.py")

_DOCS: tuple[str, ...] = (
    "docs/engineering/v4.4-signal-integration-map.md",
    "docs/architecture/continuous-agent-assurance-signals.md",
    "docs/demo/v4.4-signal-exchange-demo.md",
    "docs/engineering/v4.4-progress.md")


def technical_checks(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []
    for module in _MODULES:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/signals/{module}"))
    for sub in _SUBMODULES:
        checks.append(_file_check(repo_root, f"module {sub}", f"compat/codetrials/signals/{sub}"))
    for doc in _DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(doc).name}", doc))
    checks.extend((
        _file_check(repo_root, "release module", "compat/codetrials/release/v4_4.py"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("signals_app", "v4.4", "signals-conformance")),
        _contains_check(repo_root, "no second signer", "compat/codetrials/signals/set/token.py",
                        ("from codetrials.exchange.signing import",)),
        _contains_check(repo_root, "reuses v4.3 replay", "compat/codetrials/signals/receiver.py",
                        ("from codetrials.exchange.replay import ReplayLedger",)),
        _contains_check(repo_root, "reuses v4.3 revocation", "compat/codetrials/signals/impact.py",
                        ("from codetrials.exchange.replay import RevocationStore",)),
        _contains_check(repo_root, "API registered", "compat/codetrials/dashboard/app.py",
                        ("register_signals_api",)),
        _contains_check(repo_root, "verifier extension", "compat/codetrials/external_verify.py",
                        ("_verify_signal_artifact",)),
        _file_check(repo_root, "Python SDK", "sdk/python/codetrials_signals/__init__.py"),
        _contains_check(repo_root, "TS SDK export", "sdk/typescript/src/index.ts",
                        ("./signals.js",)),
        _file_check(repo_root, "frontend page", "frontend/app/signals/page.tsx"),
        _contains_check(repo_root, "README", "README.md", ("Continuous Agent Assurance",)),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Continuous Agent Assurance Signals",)),
        _call_check("SET signs/verifies cross-org", _set_check),
        _call_check("north-star demo revokes + proves", _demo_check),
        _call_check("conformance + adversarial suites", _conformance_check),
        _call_check("signal proof tamper detection", _proof_check),
        _call_check("pilot offer honest + metrics empty", _commercial_check),
    ))
    return checks


def _set_check() -> str:
    from codetrials.exchange import signing
    from codetrials.signals.events.model import AssuranceEvent, build_event
    from codetrials.signals.set import token as set_token
    from codetrials.signals.subjects import SignalSubject

    signer = signing.dev_signer(bytes(range(32)))
    event = build_event(AssuranceEvent(
        event_id="e", event_type="evidence-freshness-change", issuer="v",
        subject=SignalSubject("sha256:a", "v"), issued_at="t", effective_at="t",
        previous_status="fresh", current_status="stale",
        reason_codes=("SIGNAL_POLICY_REEVALUATE",)))
    claims = set_token.build_claims(event, issuer="v", audience="e", jti="j", issued_at_epoch=1000)
    tok = set_token.sign_set(claims, signer)
    if not set_token.verify_set(tok, signer.verifier_only(), audience="e", issuer="v",
                                now_epoch=1050).ok:
        raise ValueError("SET did not verify")
    return "SET signs and verifies cross-org with the public key only"


def _demo_check() -> str:
    from codetrials.signals.demo import run_demo

    summary = run_demo("revoke-after-admission")
    if not (summary["permit_revoked"] and summary["response_receipt_verified"]
            and summary["replay_blocked"]):
        raise ValueError("north-star demo did not revoke/prove/block replay")
    return "north-star demo revokes on degradation and proves via a signed response receipt"


def _conformance_check() -> str:
    from codetrials.signals import conformance

    conf = conformance.run_conformance()
    adv = conformance.run_adversarial()
    if not (conf["all_passed"] and adv["all_blocked"]):
        raise ValueError("conformance/adversarial suite failed")
    return f"conformance {conf['passed']}/{conf['total']}, adversarial all blocked"


def _proof_check() -> str:
    from codetrials.exchange import signing
    from codetrials.signals import proof

    signer = signing.dev_signer(bytes(range(32)))
    bundle = proof.build_evidence_bundle(
        original_evidence_hash="a", previous_state_hash="b", current_state_hash="c",
        event_hash="d", set_hash="e", stream_hash="f", delivery_hash="g",
        receiver_decision_hash="h", permit_impact_hash="i", response_receipt_hash="j")
    signed = proof.build_signal_proof(bundle, signer)
    if not proof.verify_signal_proof(signed, bundle, signer.verifier_only())[0]:
        raise ValueError("signal proof did not verify")
    tampered = dict(bundle)
    tampered["bundle_hash"] = "sha256:evil"
    if proof.verify_signal_proof(signed, tampered, signer.verifier_only())[0]:
        raise ValueError("tampered bundle verified")
    return "signal proof verifies and tampering fails closed"


def _commercial_check() -> str:
    from codetrials.signals import commercial

    offer = commercial.pilot_offer()
    if not offer["requires_human_legal_review"]:
        raise ValueError("pilot offer did not require human legal review")
    metrics = commercial.pilot_metrics_scaffold()["metrics"]
    if isinstance(metrics, dict) and any(
            v is not None for v in cast("dict[str, object]", metrics).values()):
        raise ValueError("pilot metrics were not empty")
    map_evidence = commercial.pilot_map()["commercial_evidence"]
    if isinstance(map_evidence, dict) and any(
            v is not None for v in cast("dict[str, object]", map_evidence).values()):
        raise ValueError("commercial evidence was not empty")
    return "pilot offer is honest (legal review required); metrics + commercial evidence empty"


def observed_commercial(repo_root: Path) -> Mapping[str, object] | None:
    path = repo_root / ".codetrials" / "signals" / "observed-commercial.json"
    if not path.is_file():
        return None
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return cast("dict[str, object]", raw) if isinstance(raw, dict) else None


def commercial_checks(observed: Mapping[str, object] | None) -> list[ReadinessCheck]:
    values = observed or {}
    return [
        ReadinessCheck(
            f"commercial (human): {m}", "ok" if values.get(m) else "warn",
            "observed evidence supplied" if values.get(m) else "human field work — not observed")
        for m in _COMMERCIAL_MILESTONES]


def v4_4_readiness(repo_root: Path) -> list[ReadinessCheck]:
    return [*technical_checks(repo_root), *commercial_checks(observed_commercial(repo_root))]


def overall_status(checks: list[ReadinessCheck], *, observed: Mapping[str, object] | None) -> str:
    technical = [c for c in checks if c.name.startswith("technical:")]
    if any(c.status == "fail" for c in technical):
        return "technically_incomplete"
    values = observed or {}
    if values.get("commercial_validation_failed"):
        return "commercial_validation_failed"
    if values.get("pilot_completed") and values.get("paid_invoice") and values.get(
            "annual_purchase_decision"):
        return "commercially_proven"
    if values.get("pilot_started"):
        return "pilot_in_progress"
    if values.get("qualified_vendor") and values.get("qualified_enterprise"):
        return "continuous_assurance_pilot_ready"
    return "technically_ready"


def v4_4_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v4_4_readiness_markdown(repo_root: Path, checks: list[ReadinessCheck]) -> str:
    summary = v4_4_readiness_summary(checks)
    status = overall_status(checks, observed=observed_commercial(repo_root))
    lines = [
        "# CodeTrials v4.4 readiness (Continuous Agent Assurance Signals)",
        "",
        f"**Overall status:** `{status}`",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
        "| Check | Status | Required | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        required = "no" if _is_optional(check) else "yes"
        lines.append(
            f"| {check.name} | {check.status} | {required} | {check.detail.replace('|', '/')} |")
    lines.extend((
        "",
        "Technical readiness and commercial proof are separate. Human commercial milestones are "
        "warnings until observed evidence is recorded in "
        "`.codetrials/signals/observed-commercial.json`; `commercially_proven` needs "
        "validated human evidence.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    from codetrials.signals.privacy import assert_signal_public_artifact

    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v4_4_readiness_summary(checks)
    status = overall_status(checks, observed=observed_commercial(repo_root))
    payload = {
        "milestone": "v4.4",
        "name": "Continuous Agent Assurance Signals",
        "overall_status": status,
        "summary": summary,
        "checks": [
            {"name": c.name, "status": c.status, "required": not _is_optional(c),
             "detail": c.detail}
            for c in checks
        ],
        "privacy": "source-free readiness; technical readiness is separate from human commercial",
    }
    assert_signal_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v4_4_readiness_markdown(repo_root, checks)
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td><td>{html.escape(c.detail)}</td></tr>"
        for c in checks)
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.4 Continuous Agent Assurance Signals readiness</title></head><body>"
        f"<h1>CodeTrials v4.4 readiness</h1><p>Overall status: {html.escape(status)}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n")
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
