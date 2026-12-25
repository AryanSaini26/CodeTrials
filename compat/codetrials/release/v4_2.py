"""v4.2 readiness for the Agent Trust Exchange.

The checklist verifies that the v4.2 exchange is wired, source-free, and connected to the existing
v3.x/v4.x proof/report/API/SDK/frontend surfaces. No background daemon runs; no live external call
runs during readiness; the exchange never issues a real credential or changes a customer system.
Checks are deterministic and suitable for tests and release packaging.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from codetrials.exchange.privacy import (
    assert_exchange_public_artifact,
    check_public_artifact_tree,
)
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v4.2-agent-trust-exchange-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"exchange: {name}", "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing")


def _contains_check(
    repo_root: Path, name: str, relative: str, needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    detail = (
        f"{relative} contains required markers" if ok
        else (f"{relative} missing {', '.join(missing)}" if path.is_file()
              else f"{relative} missing"))
    return ReadinessCheck(f"exchange: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"exchange: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"exchange: {name}", "ok", detail)


_MODULES: tuple[str, ...] = (
    "__init__.py", "admission.py", "api.py", "authority.py", "common.py", "config.py",
    "credentials.py", "demo.py", "federation.py", "feedback.py", "gateways.py", "passport.py",
    "permits.py", "policy.py", "privacy.py", "reasons.py", "schemas.py", "store.py",
)

_TESTS: tuple[str, ...] = (
    "test_exchange_foundation.py", "test_exchange_verification.py", "test_exchange_passport.py",
    "test_exchange_admission.py", "test_exchange_enforcement.py", "test_exchange_federation.py",
    "test_exchange_feedback.py", "test_exchange_productization.py",
)

_DOCS: tuple[str, ...] = (
    "docs/engineering/v4.2-agent-trust-exchange-integration-map.md",
    "docs/architecture/agent-trust-exchange.md",
    "docs/security/agent-trust-exchange-privacy-boundaries.md",
)

_FRONTEND: tuple[str, ...] = (
    "frontend/lib/data/exchange.ts",
    "frontend/components/exchange/hero.tsx",
    "frontend/components/exchange/panels.tsx",
    "frontend/app/exchange/page.tsx",
    "frontend/tests/exchange.test.tsx",
)

_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_exchange/__init__.py",
    "sdk/typescript/src/exchange.ts",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    ("frontend checks (optional)", "run npm lint/typecheck/test/build + playwright before release"),
)


def v4_2_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v4.2 readiness checklist."""
    checks: list[ReadinessCheck] = []

    for module in _MODULES:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/exchange/{module}"))
    for test in _TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))
    for path in _DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))
    for path in _FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))
    for path in _SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))

    checks.extend((
        _file_check(repo_root, "release module", "compat/codetrials/release/v4_2.py"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("v4_2_app", "v4.2 readiness")),
        _contains_check(repo_root, "exchange CLI group", "compat/codetrials/cli.py",
                        ("exchange_app",)),
        _contains_check(repo_root, "config safety invariants",
                        "compat/codetrials/exchange/config.py",
                        ("allow_background_daemon", "allow_live_issuer_registration",
                         "fail_closed")),
        _contains_check(repo_root, "privacy tree scanner", "compat/codetrials/exchange/privacy.py",
                        ("check_public_artifact_tree", "assert_exchange_public_artifact")),
        _contains_check(repo_root, "API endpoints", "compat/codetrials/exchange/api.py",
                        ("/api/exchange/v1/reasons", "/api/exchange/v1/verify")),
        _contains_check(repo_root, "dashboard registration", "compat/codetrials/dashboard/app.py",
                        ("register_exchange_api",)),
        _contains_check(repo_root, "standalone verifier", "compat/codetrials/external_verify.py",
                        ("_verify_exchange_artifact", "codetrials-exchange-trust-bundle")),
        _contains_check(repo_root, "TypeScript SDK export", "sdk/typescript/src/index.ts",
                        ("./exchange.js",)),
        _contains_check(repo_root, "frontend nav", "frontend/components/site-header.tsx",
                        ("/exchange",)),
        _contains_check(repo_root, "README", "README.md",
                        ("Agent Trust Exchange", "codetrials exchange")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Agent Trust Exchange",)),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("attack suite blocks every scenario", _attack_suite_check),
        _call_check("demo pack and privacy", _demo_pack_privacy_check),
        _call_check("public artifact guard", _privacy_guard_check),
        _call_check("deterministic admission and offline receipt", _admission_and_receipt_check),
    ))
    checks.extend(
        ReadinessCheck(f"exchange: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS)
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "exchange: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("exchange: release check", "fail", f"could not run: {error}")


def _attack_suite_check() -> str:
    from codetrials.exchange.demo import ATTACK_CASES, run_attack_suite

    results = run_attack_suite()
    blocked = sum(1 for result in results if result.blocked)
    if blocked != len(ATTACK_CASES):
        raise ValueError(f"attack suite blocked {blocked}/{len(ATTACK_CASES)}")
    return f"adversarial attack suite blocked {blocked}/{len(ATTACK_CASES)} scenarios"


def _demo_pack_privacy_check() -> str:
    from codetrials.exchange.demo import build_demo_fixture, write_demo_pack

    fixture = build_demo_fixture()
    if not fixture["admitted"]:
        raise ValueError("exchange demo fixture did not admit the north-star action")
    with tempfile.TemporaryDirectory(prefix="codetrials-exchange-readiness-") as tmp:
        out = Path(tmp) / "exchange-demo"
        write_demo_pack(out)
        check = check_public_artifact_tree(out, label="readiness_demo_pack")
    if check.status != "passed":
        raise ValueError("source-free demo pack privacy check failed")
    return "exchange demo pack generated and passed source-free privacy checks"


def _privacy_guard_check() -> str:
    safe = {"schema_version": "1.0", "decision": "allow", "capability_category": "repository_read",
            "reason_codes": ["EXCHANGE_PASSPORT_VALID"], "artifact_hash": "abc123"}
    assert_exchange_public_artifact(safe, source="v4.2-readiness.json")
    try:
        assert_exchange_public_artifact(
            {"schema_version": "1.0", "raw_credential": "eyJhbGciOi"}, source="leaky.json")
    except ValueError:
        return "public artifact guard rejects raw credentials and identifiers"
    raise ValueError("raw credential was not rejected")


def _admission_and_receipt_check() -> str:
    from codetrials.exchange.admission import verify_receipt
    from codetrials.exchange.demo import build_demo_fixture

    a = build_demo_fixture()
    b = build_demo_fixture()
    if a["admission_decision"] != b["admission_decision"]:
        raise ValueError("admission decision is not deterministic")
    from typing import cast

    receipt = a["admission_decision"]
    if not isinstance(receipt, dict):
        raise ValueError("admission decision missing")
    inner = cast("dict[str, object]", receipt).get("receipt")
    if not isinstance(inner, dict):
        raise ValueError("decision receipt did not verify")
    inner_receipt: dict[str, object] = cast("dict[str, object]", inner)
    if not verify_receipt(inner_receipt):
        raise ValueError("decision receipt did not verify")
    tampered: dict[str, object] = dict(inner_receipt)
    tampered["decision"] = "deny"
    if verify_receipt(tampered):
        raise ValueError("tampered receipt verified")
    return "admission is deterministic and the decision receipt verifies (tamper fails)"


def v4_2_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v4_2_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v4_2_readiness_summary(checks)
    lines = [
        "# CodeTrials v4.2 readiness (Agent Trust Exchange)",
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
        "Readiness reports are source-free: file presence, public-safe categories, hashes, reason "
        "codes, deterministic attack-suite status, demo-pack privacy status, and release-check "
        "status only. No background daemon runs; no live external call runs during readiness; the "
        "exchange never issues a real credential or changes a customer system.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v4_2_readiness_summary(checks)
    payload = {
        "milestone": "v4.2",
        "name": "Agent Trust Exchange",
        "summary": summary,
        "checks": [
            {"name": check.name, "status": check.status,
             "required": not _is_optional(check), "detail": check.detail}
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; no source, identities, repo/branch/org names, URLs, "
            "emails, usernames, secrets, tokens, or raw credentials"
        ),
    }
    assert_exchange_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v4_2_readiness_markdown(checks)
    assert_exchange_public_artifact(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td><td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td></tr>"
        for check in checks)
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.2 Agent Trust Exchange readiness</title></head><body>"
        "<h1>CodeTrials v4.2 readiness</h1>"
        "<p>Agent Trust Exchange</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
