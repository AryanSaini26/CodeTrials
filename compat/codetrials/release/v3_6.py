"""v3.6 readiness for the Agent Identity & Authorization Fabric.

The checklist verifies that the v3.6 identity/authorization layer is wired, source-free, fixture-
first, and connected to existing CodeTrials proof/report/feed/dashboard/API surfaces. Access review
and revocation stay dry-run and confirm-gated; no live access change runs during readiness. Checks
are deterministic and suitable for tests and release packaging.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from codetrials.identity.privacy import assert_identity_public_artifact, check_public_artifact_tree
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.6-agent-identity-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"identity: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"identity: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"identity: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"identity: {name}", "ok", detail)


_IDENTITY_MODULES: tuple[str, ...] = (
    "__init__.py", "access_review.py", "agents.py", "api.py", "authorization.py",
    "benchmark_suite.py", "claims.py", "common.py", "config.py", "delegations.py",
    "demo_fixture.py", "evidence.py", "feeds.py", "policy.py", "privacy.py", "proof.py",
    "reasons.py", "reports.py", "revocation.py", "scopes.py", "store.py", "temporal.py",
)

_IDENTITY_TESTS: tuple[str, ...] = (
    "test_identity_access_revocation.py", "test_identity_api_sdk.py", "test_identity_benchmark.py",
    "test_identity_cli_config.py", "test_identity_delegation_authorization.py",
    "test_identity_demo_fixture.py", "test_identity_docs.py", "test_identity_evidence_proof.py",
    "test_identity_feeds.py", "test_identity_integration_map.py", "test_identity_policy.py",
    "test_identity_registry_claims.py", "test_identity_reports.py",
    "test_identity_scope_temporal.py", "test_identity_security_privacy.py",
)

_IDENTITY_DOCS: tuple[str, ...] = (
    "docs/engineering/v3.6-agent-identity-integration-map.md",
    "docs/architecture/agent-identity-fabric.md",
    "docs/security/agent-identity-privacy-boundaries.md",
    "docs/demo/agent-identity-demo-script.md",
    "docs/engineering/v3.6-agent-identity-readiness.md",
)

_IDENTITY_FRONTEND: tuple[str, ...] = (
    "frontend/lib/data/identity.ts",
    "frontend/components/identity/identity-graph.tsx",
    "frontend/components/identity/panels.tsx",
    "frontend/app/identity/page.tsx",
    "frontend/tests/identity.test.tsx",
)

_IDENTITY_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_identity/__init__.py",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    ("frontend checks (optional)", "run npm lint/typecheck/test/build + playwright before release"),
)


def v3_6_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v3.6 readiness checklist."""
    checks: list[ReadinessCheck] = []

    for module in _IDENTITY_MODULES:
        checks.append(
            _file_check(repo_root, f"module {module}", f"compat/codetrials/identity/{module}"))
    for test in _IDENTITY_TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))
    for path in _IDENTITY_DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))
    for path in _IDENTITY_FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))
    for path in _IDENTITY_SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))

    checks.extend((
        _file_check(repo_root, "source-free agent fixture",
                    "fixtures/identity/agents/sample-agents.json"),
        _file_check(repo_root, "release module", "compat/codetrials/release/v3_6.py"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("v3_6_app", "v3.6 readiness")),
        _contains_check(repo_root, "identity CLI groups", "compat/codetrials/cli.py",
                        ("identity_app", "identity_policy_app", "identity_proof_app",
                         "identity_demo_app", "identity_benchmark_app")),
        _contains_check(repo_root, "config safety invariants",
                "compat/codetrials/identity/config.py",
                        ("allow_live_access_changes", "allow_live_revocation",
                         "confirm_required")),
        _contains_check(repo_root, "dry-run revocation", "compat/codetrials/identity/revocation.py",
                        ("dry_run", "confirm_required", "no live external call")),
        _contains_check(repo_root, "privacy tree scanner", "compat/codetrials/identity/privacy.py",
                        ("check_public_artifact_tree", "assert_identity_public_artifact")),
        _contains_check(repo_root, "API endpoints", "compat/codetrials/identity/api.py",
                        ("/api/identity/v1/health", "/api/identity/v1/proof/verify")),
        _contains_check(repo_root, "dashboard registration", "compat/codetrials/dashboard/app.py",
                        ("register_identity_api",)),
        _contains_check(repo_root, "README", "README.md",
                        ("Agent Identity & Authorization Fabric", "codetrials identity")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Agent Identity & Authorization Fabric", "source-free authorization")),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("benchmark suite", _benchmark_check),
        _call_check("demo pack and privacy", _demo_pack_privacy_check),
        _call_check("public artifact guard", _privacy_guard_check),
        _call_check("no live access changes", _no_live_access_check),
    ))
    checks.extend(
        ReadinessCheck(f"identity: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS)
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "identity: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("identity: release check", "fail", f"could not run: {error}")


def _benchmark_check() -> str:
    from codetrials.identity.benchmark_suite import BENCHMARK_SCENARIOS, run_benchmark

    cases = run_benchmark("all")
    matched = sum(1 for case in cases if case.matched)
    if matched != len(BENCHMARK_SCENARIOS):
        raise ValueError(f"identity benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}")
    return (
        f"deterministic identity benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)} scenarios")


def _demo_pack_privacy_check() -> str:
    from codetrials.identity.demo_fixture import build_demo_fixture, write_demo_pack

    fixture = build_demo_fixture("clean-authorized")
    if fixture["recommendation"] != "allow_with_evidence" or not fixture["proof_valid"]:
        raise ValueError("clean demo fixture did not produce a valid allow decision")
    with tempfile.TemporaryDirectory(prefix="codetrials-identity-readiness-") as tmp:
        out = Path(tmp) / "identity-demo"
        write_demo_pack(out, scenario="clean-authorized")
        check = check_public_artifact_tree(out, label="readiness_demo_pack")
    if check.status != "passed":
        raise ValueError("source-free demo pack privacy check failed")
    return "clean demo pack generated and passed source-free privacy checks"


def _privacy_guard_check() -> str:
    safe = {"schema_version": "1.0", "state": "identity_warn", "artifact_hash": "abc123",
            "source_free": True}
    assert_identity_public_artifact(safe, source="v3.6-readiness.json")
    try:
        assert_identity_public_artifact(
            {"schema_version": "1.0", "email": "person@example.invalid"},
            source="private-identity.json")
    except ValueError:
        return "public artifact guard rejects private identity fields"
    raise ValueError("private identity field was not rejected")


def _no_live_access_check() -> str:
    from codetrials.identity.revocation import apply_plan, build_plan

    plan = build_plan({"recommendation": "revoke_or_rotate"})
    result = apply_plan(plan, confirmed=True, allow_live=True)
    if result["executed"] is not False or result["dry_run"] is not True:
        raise ValueError("revocation apply must never execute live access changes")
    return "revocation apply never executes live access changes (dry-run, confirm-gated)"


def v3_6_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v3_6_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v3_6_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.6 readiness (Agent Identity & Authorization Fabric)",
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
        "codes, deterministic benchmark status, demo-pack privacy status, and release-check status "
        "only. Access review and revocation stay dry-run and confirm-gated; no live access change "
        "runs during readiness.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_6_readiness_summary(checks)
    payload = {
        "milestone": "v3.6",
        "name": "Agent Identity & Authorization Fabric",
        "summary": summary,
        "checks": [
            {"name": check.name, "status": check.status,
             "required": not _is_optional(check), "detail": check.detail}
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; no real names, emails, usernames, org/repo names, URLs, "
            "tokens, secrets, prompts, completions, traces, logs, source, diffs, or fake claims"
        ),
    }
    assert_identity_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v3_6_readiness_markdown(checks)
    assert_identity_public_artifact(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td>"
        f"<td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td>"
        "</tr>"
        for check in checks)
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v3.6 Agent Identity readiness</title></head><body>"
        "<h1>CodeTrials v3.6 readiness</h1>"
        "<p>Agent Identity &amp; Authorization Fabric</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
