"""v4.3 readiness — External Agent Trust Pilot Runtime.

Readiness is deliberately split so that **technical readiness can never masquerade as commercial
proof**. Four sections are reported separately: technical, integration, pilot-package, and human
commercial. Human commercial items are warnings until explicit *observed* evidence is supplied
through :func:`observed_commercial`, and no technical pass can convert them to completed. The
overall status is one of ``technically_incomplete``, ``technically_ready``, ``pilot_ready``,
``pilot_in_progress``, ``commercially_proven``, or ``commercial_validation_failed`` — and
``commercially_proven`` is impossible without validated human evidence.

This module starts as a Phase 0 skeleton and grows one ticket at a time; see
``docs/v4.3/progress.md``.
"""

from __future__ import annotations

import html
import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v4.3-external-agent-trust-pilot-readiness"

# Human commercial milestones — always warnings until observed evidence is supplied.
_COMMERCIAL_MILESTONES: tuple[str, ...] = (
    "vendor_discovery_calls",
    "enterprise_discovery_calls",
    "qualified_vendor",
    "qualified_enterprise",
    "bilateral_pair",
    "signed_scope",
    "paid_invoice",
    "pilot_started",
    "pilot_completed",
    "renewal_decision",
    "publishable_reference_permission",
)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name or "(human)" in check.name


def _file_check(repo_root: Path, section: str, name: str, relative: str) -> ReadinessCheck:
    ok = (repo_root / relative).exists()
    return ReadinessCheck(
        f"{section}: {name}", "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing")


def _contains_check(
    repo_root: Path, section: str, name: str, relative: str, needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [n for n in needles if n not in text]
    ok = path.is_file() and not missing
    detail = (f"{relative} contains required markers" if ok
              else (f"{relative} missing {', '.join(missing)}" if path.is_file()
                    else f"{relative} missing"))
    return ReadinessCheck(f"{section}: {name}", "ok" if ok else "fail", detail)


# Documents that must exist for the release (grows as phases land).
_DOCS_PHASE0: tuple[str, ...] = (
    "docs/v4.3/integration-map.md",
    "docs/v4.3/product-rfc.md",
    "docs/v4.3/implementation-plan.md",
    "docs/v4.3/progress.md",
)


def technical_checks(repo_root: Path) -> list[ReadinessCheck]:
    """Technical readiness checks that exist so far (Phase 0 onward)."""
    checks: list[ReadinessCheck] = []
    for doc in _DOCS_PHASE0:
        checks.append(_file_check(repo_root, "technical", f"doc {Path(doc).name}", doc))
    checks.extend((
        _file_check(repo_root, "technical", "scope guard", "compat/codetrials/exchange/scope.py"),
        _file_check(repo_root, "technical", "readiness module",
                "compat/codetrials/release/v4_3.py"),
        _contains_check(repo_root, "technical", "v4.3 reason codes",
                        "compat/codetrials/exchange/reasons.py",
                        ("EXCHANGE_SIGNATURE_INVALID", "EXCHANGE_PERMIT_REPLAY",
                         "EXCHANGE_POSTURE_DEGRADED")),
        _contains_check(repo_root, "technical", "v4.3 storage kinds",
                        "compat/codetrials/exchange/store.py", ("replay", "pilot", "metrics")),
        _contains_check(repo_root, "technical", "CLI namespace", "compat/codetrials/cli.py",
                        ("v4_3_app", "v4.3")),
        _call_check("technical", "scope guard rejects mis-positioning", _scope_guard_check),
    ))
    # Phase 1 — public-key signing and cross-organization trust.
    for module in ("ed25519_ref", "signing", "envelope", "issuers", "trust_bundle"):
        checks.append(_file_check(
            repo_root, "technical", f"module {module}",
            f"compat/codetrials/exchange/{module}.py"))
    checks.append(
        _call_check("technical", "cross-org public-key signing verifies", _signing_check))
    # Phase 2 — Assurance Passport v2.
    for module in ("action_profiles", "evidence_manifest", "delegation", "passport_v2"):
        checks.append(_file_check(
            repo_root, "technical", f"module {module}",
            f"compat/codetrials/exchange/{module}.py"))
    checks.append(_call_check("technical", "passport v2 mint/verify + evidence binding",
                              _passport_check))
    # Phase 3 — policy, admission, receipts, permits, replay/revocation.
    for module in ("policy_v2", "admission_v2", "receipts_v2", "permits_v2", "replay"):
        checks.append(_file_check(
            repo_root, "technical", f"module {module}",
            f"compat/codetrials/exchange/{module}.py"))
    checks.append(_call_check(
        "technical", "admission evaluator + permit/receipt", _admission_check))
    # Phase 4 — MCP relying-party enforcement.
    checks.append(_file_check(
        repo_root, "technical", "module mcp_adapter", "compat/codetrials/exchange/mcp_adapter.py"))
    checks.append(_contains_check(
        repo_root, "technical", "MCP normalizer rejects raw tokens",
        "compat/codetrials/exchange/mcp_adapter.py",
        ("_FORBIDDEN_MCP_KEYS", "normalize_mcp_context", "map_tool_to_profile")))
    # Phase 5 — GitHub relying-party enforcement.
    checks.append(_file_check(
        repo_root, "technical", "module github_adapter",
        "compat/codetrials/exchange/github_adapter.py"))
    checks.append(_contains_check(
        repo_root, "technical", "GitHub reuses v3.4 webhook verify + re-evaluation",
        "compat/codetrials/exchange/github_adapter.py",
        ("verify_github_webhook", "REEVALUATION_TRIGGERS", "check_run_preview")))
    return checks


def _call_check(section: str, name: str, fn: object) -> ReadinessCheck:
    try:
        detail = fn() if callable(fn) else ""
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"{section}: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"{section}: {name}", "ok", str(detail))


def _scope_guard_check() -> str:
    from codetrials.exchange.scope import is_in_scope, scope_summary

    if is_in_scope("CodeTrials is a certificate authority and hosted SaaS."):
        raise ValueError("scope guard failed to reject out-of-scope positioning")
    if is_in_scope("This is commercially proven with paying customers."):
        raise ValueError("scope guard failed to reject a commercial-proof claim")
    scope_summary()  # must render in scope
    return "scope guard rejects out-of-scope positioning and fabricated commercial claims"


def _signing_check() -> str:
    from codetrials.exchange import envelope, issuers, signing, trust_bundle

    signer = signing.dev_signer(bytes(range(32)))
    env = envelope.wrap("assurance_passport", {"passport_id": "p1"}, signer)
    metadata = issuers.build_issuer_metadata(
        issuer_id="vendor-a", display_category="vendor", provider=signer)
    bundle = trust_bundle.import_issuer(trust_bundle.TrustBundle(bundle_id="ent-1"), metadata)
    provider, reason = trust_bundle.verifier_for(
        bundle, issuer_id="vendor-a", key_id=signer.key_id(), algorithm="ed25519")
    if provider is None or reason or not envelope.verify_envelope(env, provider):
        raise ValueError("cross-org public-key verification failed")
    # A wrong key must fail closed.
    other = signing.dev_signer(bytes(range(1, 33)))
    if envelope.verify_envelope(env, other.verifier_only()):
        raise ValueError("verification did not fail for a wrong key")
    return "vendor signs with a private key; enterprise verifies with the public key only"


def _passport_check() -> str:
    from codetrials.exchange import evidence_manifest, passport_v2, signing
    from codetrials.exchange.delegation import DelegatedAuthority
    from codetrials.exchange.evidence_manifest import EvidenceEntry

    signer = signing.dev_signer(bytes(range(32)))
    manifest = evidence_manifest.build_manifest([
        EvidenceEntry("identity", "sha256:id"), EvidenceEntry("change", "sha256:ch")])
    authority = DelegatedAuthority(
        sponsor_category="organization", delegator_category="service", vendor_id="vendor-a",
        agent_subject_hash="sha256:agent", task_category="code_review",
        resource_category="repository", granted_scopes=("repository_read",))
    spec = passport_v2.PassportSpec(
        passport_id="p-1", issuer_id="vendor-a",
        subject=passport_v2.PassportSubject("sha256:agent", "coding_agent", "sha256:rel"),
        authority=authority, evidence_manifest=manifest,
        assurance_profiles=("github_metadata_read",), objective_statuses={"x": "met"})
    passport = passport_v2.mint_passport(spec, signer)
    result = passport_v2.verify_passport(passport, signer.verifier_only())
    if not result.ok:
        raise ValueError("passport v2 did not verify")
    if not evidence_manifest.manifest_intact(manifest):
        raise ValueError("evidence manifest integrity check failed")
    return "passport v2 mints, verifies cross-org, and binds an intact evidence manifest"


def _admission_check() -> str:
    from codetrials.exchange import (
        admission_v2,
        evidence_manifest,
        issuers,
        passport_v2,
        policy_v2,
        signing,
        trust_bundle,
    )
    from codetrials.exchange.delegation import DelegatedAuthority
    from codetrials.exchange.evidence_manifest import EvidenceEntry

    signer = signing.dev_signer(bytes(range(32)))
    manifest = evidence_manifest.build_manifest([
        EvidenceEntry("identity", "sha256:id"), EvidenceEntry("change", "sha256:ch")])
    authority = DelegatedAuthority(
        sponsor_category="organization", delegator_category="service", vendor_id="vendor-a",
        agent_subject_hash="sha256:agent", task_category="review", resource_category="repository",
        granted_scopes=("repository_read",))
    spec = passport_v2.PassportSpec(
        passport_id="p-1", issuer_id="vendor-a",
        subject=passport_v2.PassportSubject("sha256:agent", "coding_agent", "sha256:rel"),
        authority=authority, evidence_manifest=manifest,
        assurance_profiles=("github_metadata_read",), objective_statuses={"x": "met"})
    passport = passport_v2.mint_passport(spec, signer)
    metadata = issuers.build_issuer_metadata(
        issuer_id="vendor-a", display_category="vendor", provider=signer)
    bundle = trust_bundle.import_issuer(trust_bundle.TrustBundle(bundle_id="ent-1"), metadata)
    request = admission_v2.AdmissionRequestV2(
        request_id="r", audience="ent", action_category="read",
        action_profile="github_metadata_read", resource_category="repository",
        resource_category_hash="sha256:res", issuer_id="vendor-a", key_id=signer.key_id())
    policy = policy_v2.default_policy_v2("ent", "vendor-a")
    decision = admission_v2.evaluate_admission(
        request, passport_envelope=passport, bundle=bundle, policy=policy, authority=authority,
        manifest=manifest)
    if decision.decision != "admit":
        raise ValueError(f"expected admit, got {decision.decision}: {decision.reason_codes}")
    return "admission evaluator admits a read-only action deterministically and fails closed"


def integration_checks(repo_root: Path) -> list[ReadinessCheck]:
    """Integration readiness (API/SDK/verifier/UI)."""
    return [
        _contains_check(repo_root, "integration", "Exchange v2 API",
                        "compat/codetrials/exchange/api.py",
                        ("register_exchange_v2_api", "/api/exchange/v2/passports/verify")),
        _contains_check(repo_root, "integration", "dashboard registers v2",
                        "compat/codetrials/dashboard/app.py", ("register_exchange_v2_api",)),
        _contains_check(repo_root, "integration", "Python SDK v2",
                        "sdk/python/codetrials_exchange/__init__.py",
                        ("ExchangeV2Client", "PassportClient")),
        _contains_check(repo_root, "integration", "TypeScript SDK v2",
                        "sdk/typescript/src/exchange.ts", ("ExchangeV2Client",)),
        _contains_check(repo_root, "integration", "standalone verifier v2",
                        "compat/codetrials/external_verify.py", ("_verify_envelope_v2",)),
        _file_check(repo_root, "integration", "pilot UI page",
                    "frontend/app/exchange/pilot/page.tsx"),
        _file_check(repo_root, "integration", "pilot UI test",
                    "frontend/tests/exchange-pilot.test.tsx"),
    ]


def pilot_package_checks(repo_root: Path) -> list[ReadinessCheck]:
    """Pilot-package readiness (bilateral lab, appliance)."""
    checks: list[ReadinessCheck] = [
        _file_check(repo_root, "pilot", "module bilateral",
                    "compat/codetrials/exchange/bilateral.py"),
        _call_check("pilot", "bilateral demo admits with no shared secret", _bilateral_demo_check),
        _call_check("pilot", "bilateral attack suite blocks everything", _bilateral_attack_check),
        _file_check(repo_root, "pilot", "module pilot_appliance",
                    "compat/codetrials/exchange/pilot_appliance.py"),
        _call_check("pilot", "appliance + doctor + run-once + metrics", _appliance_check),
        _file_check(repo_root, "pilot", "module pilot_offer",
                    "compat/codetrials/exchange/pilot_offer.py"),
        _file_check(repo_root, "pilot", "module demo_pack_v43",
                    "compat/codetrials/exchange/demo_pack_v43.py"),
        _call_check("pilot", "offer honest + demo pack source-free", _offer_and_pack_check),
    ]
    return checks


def _offer_and_pack_check() -> str:
    import tempfile
    from pathlib import Path as _Path

    from codetrials.exchange import demo_pack_v43, pilot_offer
    from codetrials.exchange.privacy import check_public_artifact_tree

    offer = pilot_offer.pilot_offer()
    if not offer["requires_human_legal_review"]:
        raise ValueError("pilot offer did not require human legal review")
    commercial = pilot_offer.pilot_map()["commercial_success_criteria"]
    if isinstance(commercial, dict) and any(
            v is not None for v in cast("dict[str, object]", commercial).values()):
        raise ValueError("commercial success criteria were not empty")
    with tempfile.TemporaryDirectory(prefix="codetrials-v43-demo-readiness-") as tmp:
        out = demo_pack_v43.write_demo_pack(_Path(tmp) / "v43-demo")
        if check_public_artifact_tree(out, label="readiness").status != "passed":
            raise ValueError("v4.3 demo pack failed the source-free privacy check")
    return "pilot offer is honest (legal review required, empty commercial criteria); pack clean"


def _appliance_check() -> str:
    import tempfile
    from pathlib import Path as _Path

    from codetrials.exchange import pilot_appliance
    from codetrials.exchange.privacy import check_public_artifact_tree

    doctor = pilot_appliance.onboarding_doctor()
    if doctor["state"] != "ready":
        raise ValueError("onboarding doctor not ready on a clean workspace")
    run = pilot_appliance.run_once()
    if not run["admitted"] or not run["external_actions_dry_run"]:
        raise ValueError("run-once did not admit in dry-run mode")
    metrics = pilot_appliance.pilot_metrics_scaffold()
    values = metrics["metrics"]
    if isinstance(values, dict):
        typed_values = cast("dict[str, object]", values)
        if any(v is not None for v in typed_values.values()):
            raise ValueError("pilot metrics did not ship empty")
    with tempfile.TemporaryDirectory(prefix="codetrials-appliance-readiness-") as tmp:
        out = pilot_appliance.generate_appliance(_Path(tmp) / "appliance")
        if check_public_artifact_tree(out, label="readiness").status != "passed":
            raise ValueError("appliance bundle failed the source-free privacy check")
    return "appliance generates secret-free bundles; doctor, run-once, and metrics are honest"


def _bilateral_demo_check() -> str:
    from codetrials.exchange.bilateral import run_bilateral_demo

    demo = run_bilateral_demo()
    if not demo["no_shared_signing_secret"]:
        raise ValueError("bilateral demo shared a signing secret")
    if not demo["admitted"]:
        raise ValueError("bilateral demo did not admit the trusted flow")
    return "vendor and enterprise are separate trust domains with no shared signing secret"


def _bilateral_attack_check() -> str:
    from codetrials.exchange.bilateral import run_attack_suite

    report = run_attack_suite()
    if not report["all_blocked"]:
        raise ValueError("bilateral attack suite did not block every scenario")
    return f"bilateral attack suite blocked {report['blocked']}/{report['total']} scenarios"


def commercial_checks(observed: Mapping[str, object] | None) -> list[ReadinessCheck]:
    """Human commercial milestones — warnings until explicit observed evidence is supplied."""
    values = observed or {}
    checks: list[ReadinessCheck] = []
    for milestone in _COMMERCIAL_MILESTONES:
        supplied = milestone in values and bool(values[milestone])
        status = "ok" if supplied else "warn"
        detail = ("observed evidence supplied" if supplied
                  else "human field work — not started / not observed")
        checks.append(ReadinessCheck(f"commercial (human): {milestone}", status, detail))
    return checks


def observed_commercial(repo_root: Path) -> Mapping[str, object] | None:
    """Load explicit observed commercial evidence if a human recorded it; else ``None``."""
    path = repo_root / ".codetrials" / "exchange" / "pilot" / "observed-commercial.json"
    if not path.is_file():
        return None
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(raw, dict):
        return cast("dict[str, object]", raw)
    return None


def v4_3_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the full v4.3 readiness checklist across all four sections."""
    observed = observed_commercial(repo_root)
    return [
        *technical_checks(repo_root),
        *integration_checks(repo_root),
        *pilot_package_checks(repo_root),
        *commercial_checks(observed),
    ]


def overall_status(checks: list[ReadinessCheck], *, observed: Mapping[str, object] | None) -> str:
    """Compute the honest overall status; commercially_proven needs validated human evidence."""
    technical = [c for c in checks if c.name.startswith("technical:")]
    technical_fail = any(c.status == "fail" for c in technical)
    if technical_fail:
        return "technically_incomplete"
    pilot = [c for c in checks if c.name.startswith("pilot:") and not _is_optional(c)]
    pilot_ready = pilot and all(c.status == "ok" for c in pilot)

    values = observed or {}
    started = bool(values.get("pilot_started"))
    completed = bool(values.get("pilot_completed"))
    paid = bool(values.get("paid_invoice"))
    renewal = bool(values.get("renewal_decision"))

    if completed and paid and renewal:
        return "commercially_proven"
    if started and not (completed and paid):
        return "pilot_in_progress"
    if values.get("commercial_validation_failed"):
        return "commercial_validation_failed"
    if pilot_ready:
        return "pilot_ready"
    return "technically_ready"


def v4_3_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v4_3_readiness_markdown(repo_root: Path, checks: list[ReadinessCheck]) -> str:
    summary = v4_3_readiness_summary(checks)
    status = overall_status(checks, observed=observed_commercial(repo_root))
    lines = [
        "# CodeTrials v4.3 readiness (External Agent Trust Pilot Runtime)",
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
        "warnings until explicit observed evidence is recorded in "
        "`.codetrials/exchange/pilot/observed-commercial.json`; no technical pass converts them to "
        "completed, and `commercially_proven` is impossible without validated human evidence.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    from codetrials.exchange.privacy import assert_exchange_public_artifact

    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v4_3_readiness_summary(checks)
    status = overall_status(checks, observed=observed_commercial(repo_root))
    payload = {
        "milestone": "v4.3",
        "name": "External Agent Trust Pilot Runtime",
        "overall_status": status,
        "summary": summary,
        "checks": [
            {"name": c.name, "status": c.status, "required": not _is_optional(c),
             "detail": c.detail}
            for c in checks
        ],
        "privacy": (
            "source-free readiness report; technical readiness is separate from human commercial "
            "proof, which is never fabricated"
        ),
    }
    assert_exchange_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v4_3_readiness_markdown(repo_root, checks)
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.name)}</td><td>{html.escape(c.status)}</td>"
        f"<td>{'no' if _is_optional(c) else 'yes'}</td>"
        f"<td>{html.escape(c.detail)}</td></tr>"
        for c in checks)
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.3 External Agent Trust Pilot readiness</title></head><body>"
        f"<h1>CodeTrials v4.3 readiness</h1><p>Overall status: {html.escape(status)}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
