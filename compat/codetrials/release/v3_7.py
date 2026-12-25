"""v3.7 readiness for Agentic Exposure Management.

The checklist verifies that the v3.7 exposure layer is wired, source-free, fixture-first, and
connected to existing CodeTrials proof/report/feed/dashboard/API surfaces. Blast-radius simulations
stay safe and non-exploitative; remediation stays dry-run and confirm-gated; no live cloud/network
scan runs during readiness. Checks are deterministic and suitable for tests and release packaging.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from codetrials.exposure.privacy import assert_exposure_public_artifact, check_public_artifact_tree
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.7-agentic-exposure-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"exposure: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"exposure: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"exposure: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"exposure: {name}", "ok", detail)


_EXPOSURE_MODULES: tuple[str, ...] = (
    "__init__.py", "adapters.py", "api.py", "benchmark_suite.py", "chokepoints.py", "common.py",
    "config.py", "demo_fixture.py", "evidence.py", "feeds.py", "graph.py", "paths.py",
    "policy_sim.py", "privacy.py", "proof.py", "reasons.py", "remediation.py", "reports.py",
    "scorecard.py", "simulate.py", "store.py",
)

_EXPOSURE_TESTS: tuple[str, ...] = (
    "test_exposure_adapters.py", "test_exposure_api_sdk.py", "test_exposure_benchmark.py",
    "test_exposure_blast_radius.py", "test_exposure_chokepoints.py", "test_exposure_cli_config.py",
    "test_exposure_demo_fixture.py", "test_exposure_docs.py", "test_exposure_evidence_proof.py",
    "test_exposure_feeds.py", "test_exposure_graph.py", "test_exposure_integration_map.py",
    "test_exposure_paths.py", "test_exposure_policy_sim.py", "test_exposure_reports.py",
    "test_exposure_scorecard_remediation.py", "test_exposure_security_privacy.py",
)

_EXPOSURE_DOCS: tuple[str, ...] = (
    "docs/engineering/v3.7-agentic-exposure-integration-map.md",
    "docs/architecture/agentic-exposure-management.md",
    "docs/architecture/agentic-exposure-graph.md",
    "docs/architecture/blast-radius-simulator.md",
    "docs/architecture/control-choke-points.md",
    "docs/architecture/counterfactual-policy-simulator.md",
    "docs/security/exposure-privacy-boundaries.md",
    "docs/security/exposure-remediation-boundaries.md",
    "docs/demo/agentic-exposure-demo-script.md",
    "docs/engineering/v3.7-agentic-exposure-readiness.md",
)

_EXPOSURE_FRONTEND: tuple[str, ...] = (
    "frontend/lib/data/exposure.ts",
    "frontend/components/exposure/exposure-graph.tsx",
    "frontend/components/exposure/panels.tsx",
    "frontend/app/exposure/page.tsx",
    "frontend/tests/exposure.test.tsx",
)

_EXPOSURE_SDK_FILES: tuple[str, ...] = (
    "sdk/python/codetrials_exposure/__init__.py",
    "sdk/typescript/src/exposure.ts",
)

_OPTIONAL_COMMANDS: tuple[tuple[str, str], ...] = (
    ("ruff (optional)", "run `uv run ruff check .` before release"),
    ("pyright (optional)", "run `uv run pyright` before release"),
    ("pytest (optional)", "run `uv run pytest` before release"),
    ("frontend checks (optional)", "run npm lint/typecheck/test/build + playwright before release"),
)


def v3_7_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the v3.7 readiness checklist."""
    checks: list[ReadinessCheck] = []

    for module in _EXPOSURE_MODULES:
        checks.append(
            _file_check(repo_root, f"module {module}", f"compat/codetrials/exposure/{module}"))
    for test in _EXPOSURE_TESTS:
        checks.append(_file_check(repo_root, f"test {test}", f"tests/{test}"))
    for path in _EXPOSURE_DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))
    for path in _EXPOSURE_FRONTEND:
        checks.append(_file_check(repo_root, f"frontend {Path(path).name}", path))
    for path in _EXPOSURE_SDK_FILES:
        checks.append(_file_check(repo_root, f"SDK {Path(path).name}", path))

    checks.extend((
        _file_check(repo_root, "source-free graph fixture",
                    "fixtures/exposure/graphs/sample-graph.json"),
        _file_check(repo_root, "policy fixture",
                    "fixtures/exposure/policies/reduce-mcp-network-scope.yaml"),
        _file_check(repo_root, "release module", "compat/codetrials/release/v3_7.py"),
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("v3_7_app", "v3.7 readiness")),
        _contains_check(repo_root, "exposure CLI groups", "compat/codetrials/cli.py",
                        ("exposure_app", "exposure_graph_app", "exposure_blast_app",
                         "exposure_proof_app", "exposure_benchmark_app")),
        _contains_check(repo_root, "config safety invariants",
                "compat/codetrials/exposure/config.py",
                        ("allow_live_discovery", "allow_live_remediation", "confirm_required")),
        _contains_check(repo_root, "dry-run remediation",
                "compat/codetrials/exposure/remediation.py",
                        ("dry_run", "confirm_required", "no live call")),
        _contains_check(repo_root, "privacy tree scanner", "compat/codetrials/exposure/privacy.py",
                        ("check_public_artifact_tree", "assert_exposure_public_artifact")),
        _contains_check(repo_root, "API endpoints", "compat/codetrials/exposure/api.py",
                        ("/api/exposure/v1/graph/build", "/api/exposure/v1/proof/verify")),
        _contains_check(repo_root, "dashboard registration", "compat/codetrials/dashboard/app.py",
                        ("register_exposure_api",)),
        _contains_check(repo_root, "README", "README.md",
                        ("Agentic Exposure Management", "codetrials exposure")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md",
                        ("Agentic Exposure Management", "blast radius")),
    ))

    checks.extend((
        _release_check(repo_root),
        _call_check("benchmark suite", _benchmark_check),
        _call_check("demo pack and privacy", _demo_pack_privacy_check),
        _call_check("public artifact guard", _privacy_guard_check),
        _call_check("no live remediation", _no_live_remediation_check),
    ))
    checks.extend(
        ReadinessCheck(f"exposure: {name}", "warn", detail)
        for name, detail in _OPTIONAL_COMMANDS)
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "exposure: release check", "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing")
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("exposure: release check", "fail", f"could not run: {error}")


def _benchmark_check() -> str:
    from codetrials.exposure.benchmark_suite import BENCHMARK_SCENARIOS, run_benchmark

    cases = run_benchmark("all")
    matched = sum(1 for case in cases if case.matched)
    if matched != len(BENCHMARK_SCENARIOS):
        raise ValueError(f"exposure benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)}")
    return (
        f"deterministic exposure benchmark matched {matched}/{len(BENCHMARK_SCENARIOS)} scenarios")


def _demo_pack_privacy_check() -> str:
    from codetrials.exposure.demo_fixture import build_demo_fixture, write_demo_pack

    fixture = build_demo_fixture("exposure-default")
    if not fixture["proof_valid"]:
        raise ValueError("exposure demo fixture did not produce a valid proof")
    with tempfile.TemporaryDirectory(prefix="codetrials-exposure-readiness-") as tmp:
        out = Path(tmp) / "exposure-demo"
        write_demo_pack(out, scenario="exposure-default")
        check = check_public_artifact_tree(out, label="readiness_demo_pack")
    if check.status != "passed":
        raise ValueError("source-free demo pack privacy check failed")
    return "exposure demo pack generated and passed source-free privacy checks"


def _privacy_guard_check() -> str:
    safe = {"schema_version": "1.0", "state": "exposure_low", "artifact_hash": "abc123",
            "node_category": "agent_identity"}
    assert_exposure_public_artifact(safe, source="v3.7-readiness.json")
    try:
        assert_exposure_public_artifact(
            {"schema_version": "1.0", "repo_name": "acme/app"}, source="private-exposure.json")
    except ValueError:
        return "public artifact guard rejects private exposure fields"
    raise ValueError("private exposure field was not rejected")


def _no_live_remediation_check() -> str:
    from codetrials.exposure.remediation import apply_plan, build_plan

    plan = build_plan()
    result = apply_plan(plan, confirmed=True, allow_live=True)
    if result["executed"] is not False or result["dry_run"] is not True:
        raise ValueError("remediation apply must never execute live changes")
    return "remediation apply never executes live changes (dry-run, confirm-gated)"


def v3_7_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v3_7_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v3_7_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.7 readiness (Agentic Exposure Management)",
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
        "only. Blast-radius simulations stay safe and non-exploitative; remediation stays dry-run "
        "and confirm-gated; no live cloud/network scan runs during readiness.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_7_readiness_summary(checks)
    payload = {
        "milestone": "v3.7",
        "name": "Agentic Exposure Management",
        "summary": summary,
        "checks": [
            {"name": check.name, "status": check.status,
             "required": not _is_optional(check), "detail": check.detail}
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; no source, graph internals, names, URLs, "
            "repo/branch/org names, paths, emails, usernames, secrets, tokens, cloud/IAM ids"
        ),
    }
    assert_exposure_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = v3_7_readiness_markdown(checks)
    assert_exposure_public_artifact(markdown, source=f"{REPORT_STEM}.md")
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
        "<title>v3.7 Agentic Exposure readiness</title></head><body>"
        "<h1>CodeTrials v3.7 readiness</h1>"
        "<p>Agentic Exposure Management</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
