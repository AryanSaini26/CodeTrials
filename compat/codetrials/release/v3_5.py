"""v3.5 readiness for the MCP Trust Fabric + Tool Posture Scanner.

The checklist verifies that the v3.5 MCP posture layer is wired, source-free, fixture-first,
and connected to existing CodeTrials proof/report/dashboard/API surfaces. Expensive gates remain
in CI and local release commands; this module runs deterministic checks suitable for tests and
release packaging.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, check_public_artifact_tree
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.5-mcp-trust-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"mcp-trust: {name}",
        "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing",
    )


def _contains_check(
    repo_root: Path,
    name: str,
    relative: str,
    needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    detail = (
        f"{relative} contains required markers"
        if ok
        else f"{relative} missing {', '.join(missing)}"
        if path.is_file()
        else f"{relative} missing"
    )
    return ReadinessCheck(f"mcp-trust: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"mcp-trust: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"mcp-trust: {name}", "ok", detail)


_MCP_MODULES: tuple[str, ...] = (
    "__init__.py",
    "api.py",
    "attestation.py",
    "auth.py",
    "benchmark_suite.py",
    "bom.py",
    "config.py",
    "dashboard.py",
    "demo_pack.py",
    "evidence.py",
    "feed.py",
    "inventory.py",
    "permissions.py",
    "policy.py",
    "privacy.py",
    "proof.py",
    "report.py",
    "risk.py",
    "store.py",
)

_MCP_TESTS: tuple[str, ...] = (
    "test_mcp_trust_api_sdk.py",
    "test_mcp_trust_auth_oauth.py",
    "test_mcp_trust_benchmark_suite.py",
    "test_mcp_trust_cli_config.py",
    "test_mcp_trust_dashboard.py",
    "test_mcp_trust_demo_pack.py",
    "test_mcp_trust_descriptor_drift.py",
    "test_mcp_trust_docs.py",
    "test_mcp_trust_evidence_proof.py",
    "test_mcp_trust_feeds.py",
    "test_mcp_trust_integration_map.py",
    "test_mcp_trust_inventory.py",
    "test_mcp_trust_permissions_attestation.py",
    "test_mcp_trust_policy_bom.py",
    "test_mcp_trust_readiness.py",
    "test_mcp_trust_report_artifacts.py",
    "test_mcp_trust_security_privacy.py",
)

_MCP_DOCS: tuple[str, ...] = (
    "docs/engineering/v3.5-mcp-trust-integration-map.md",
    "docs/architecture/mcp-trust-fabric.md",
    "docs/architecture/mcp-tool-proxy.md",
    "docs/security/mcp-trust-privacy-boundaries.md",
    "docs/security/mcp-tool-poisoning.md",
    "docs/demo/mcp-trust-demo-script.md",
    "docs/engineering/v3.5-mcp-trust-readiness.md",
)

_MCP_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_mcp_trust/__init__.py",
    "sdk/typescript/src/mcp-trust.ts",
)

_MCP_DASHBOARD_FILES: tuple[str, ...] = (
    "compat/codetrials/dashboard/templates/mcp_trust.html",
    "compat/codetrials/dashboard/templates/mcp_trust_section.html",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    (
        "release check command (optional)",
        "run `uv run python -m codetrials.release.check` before release",
    ),
)


def v3_5_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v3.5 readiness checklist."""

    checks: list[ReadinessCheck] = []

    for module in _MCP_MODULES:
        checks.append(
            _file_check(repo_root, f"module {module}", f"compat/codetrials/mcp_trust/{module}")
        )

    for test in _MCP_TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))

    for path in _MCP_DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))

    for path in _MCP_SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))

    for path in _MCP_DASHBOARD_FILES:
        checks.append(_file_check(repo_root, f"dashboard {Path(path).name}", path))

    checks.extend((
        _file_check(
            repo_root,
            "source-free fixture",
            "fixtures/mcp_trust/servers/source-free-sample.json",
        ),
        _file_check(repo_root, "release module", "compat/codetrials/release/v3_5.py"),
        _contains_check(
            repo_root,
            "CLI namespace",
            "compat/codetrials/cli.py",
            ("v3_5_app", "v3.5 readiness"),
        ),
        _contains_check(
            repo_root,
            "MCP Trust CLI groups",
            "compat/codetrials/cli.py",
            (
                "mcp_trust_app",
                "mcp_trust_benchmark_app",
                "mcp_trust_demo_app",
                "mcp_trust_privacy_app",
            ),
        ),
        _contains_check(
            repo_root,
            "source-free storage guard",
            "compat/codetrials/mcp_trust/store.py",
            ("assert_mcp_public_artifact", "save_latest"),
        ),
        _contains_check(
            repo_root,
            "privacy tree scanner",
            "compat/codetrials/mcp_trust/privacy.py",
            ("check_public_artifact_tree", "MCP_PRIVACY_PUBLIC_GUARD_REJECTED"),
        ),
        _contains_check(
            repo_root,
            "dashboard route",
            "compat/codetrials/mcp_trust/dashboard.py",
            ("/mcp-trust", "mcp_trust.html"),
        ),
        _contains_check(
            repo_root,
            "API endpoints",
            "compat/codetrials/mcp_trust/api.py",
            ("/api/mcp-trust/v1/health", "/api/mcp-trust/v1/report"),
        ),
        _contains_check(
            repo_root,
            "README",
            "README.md",
            ("MCP Trust Fabric + Tool Posture Scanner", "codetrials mcp-trust"),
        ),
        _contains_check(
            repo_root,
            "CHANGELOG",
            "CHANGELOG.md",
            ("MCP Trust Fabric + Tool Posture Scanner", "privacy hardening"),
        ),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("benchmark suite", _benchmark_check),
        _call_check("demo pack and privacy", _demo_pack_privacy_check),
        _call_check("public artifact guard", _privacy_guard_check),
    ))
    checks.extend(
        ReadinessCheck(f"mcp-trust: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS
    )
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "mcp-trust: release check",
            "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("mcp-trust: release check", "fail", f"could not run: {error}")


def _benchmark_check() -> str:
    from codetrials.mcp_trust.benchmark_suite import BENCHMARK_SCENARIOS, run_mcp_trust_benchmark

    cases = run_mcp_trust_benchmark("all")
    matched = sum(1 for case in cases if case.matched)
    if matched != len(BENCHMARK_SCENARIOS):
        raise ValueError(f"MCP Trust benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}")
    return (
        "deterministic MCP Trust benchmark matched "
        f"{matched}/{len(BENCHMARK_SCENARIOS)} scenarios"
    )


def _demo_pack_privacy_check() -> str:
    from codetrials.mcp_trust.demo_pack import build_demo_fixture, generate_demo_pack

    fixture = build_demo_fixture("trusted-local-github")
    if fixture.policy_decision != "mcp_trusted" or not fixture.proof_valid:
        raise ValueError("trusted local demo fixture did not produce a valid trusted proof")
    with tempfile.TemporaryDirectory(prefix="codetrials-mcp-readiness-") as tmp:
        out = generate_demo_pack("trusted-local-github", Path(tmp) / "mcp-trust-demo")
        check = check_public_artifact_tree(out, label="readiness_demo_pack")
    if check.status != "passed":
        raise ValueError("source-free demo pack privacy check failed")
    return "trusted demo pack generated and passed source-free privacy checks"


def _privacy_guard_check() -> str:
    safe = {
        "schema_version": "3.5",
        "state": "mcp_trust_readiness_ready",
        "artifact_hash": "abc123",
        "source_free": True,
    }
    assert_mcp_public_artifact(safe, source="v3.5-readiness.json")
    try:
        assert_mcp_public_artifact(
            {"schema_version": "3.5", "tool_description": "private descriptor body"},
            source="private-mcp.json",
        )
    except ValueError:
        return "public artifact guard rejects private MCP descriptor fields"
    raise ValueError("private MCP field was not rejected")


def v3_5_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v3_5_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v3_5_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.5 readiness (MCP Trust Fabric + Tool Posture Scanner)",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
        "| Check | Status | Required | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        required = "no" if _is_optional(check) else "yes"
        lines.append(
            f"| {check.name} | {check.status} | {required} | "
            f"{check.detail.replace('|', '/')} |"
        )
    lines.extend((
        "",
        "Readiness reports are source-free: file presence, public-safe categories, hashes, "
        "reason codes, deterministic benchmark status, demo-pack privacy status, and release-check "
        "status only. MCP Trust local discovery remains confirm-gated and no live MCP server scan "
        "runs during readiness.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_5_readiness_summary(checks)
    payload = {
        "milestone": "v3.5",
        "name": "MCP Trust Fabric + Tool Posture Scanner",
        "summary": summary,
        "checks": [
            {
                "name": check.name,
                "status": check.status,
                "required": not _is_optional(check),
                "detail": check.detail,
            }
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; no private MCP descriptors, prompts, completions, "
            "tool outputs, traces, logs, credentials, server identifiers, or fake claims"
        ),
    }
    assert_mcp_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    markdown = v3_5_readiness_markdown(checks)
    assert_mcp_public_artifact(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td>"
        f"<td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td>"
        "</tr>"
        for check in checks
    )
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v3.5 MCP Trust readiness</title></head><body>"
        "<h1>CodeTrials v3.5 readiness</h1>"
        "<p>MCP Trust Fabric + Tool Posture Scanner</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free readiness report generated from local deterministic checks "
        "only.</em></p>"
        "</body></html>\n"
    )
    assert_mcp_public_artifact(document, source=f"{REPORT_STEM}.html")
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
