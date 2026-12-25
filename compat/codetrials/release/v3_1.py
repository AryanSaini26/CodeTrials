"""v3.1 readiness for the Public Launch Surface milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.1-public-launch-surface-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"market: {name}",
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
        f"{relative} exposes {', '.join(needles)}"
        if ok
        else f"{relative} missing {', '.join(missing)}" if path.is_file() else f"{relative} missing"
    )
    return ReadinessCheck(f"market: {name}", "ok" if ok else "fail", detail)


def v3_1_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return deterministic v3.1 Public Launch Surface readiness checks."""

    checks: list[ReadinessCheck] = []

    modules = (
        "analytics",
        "api",
        "benchmark_suite",
        "config",
        "demo_pack",
        "demo_request",
        "demo_site",
        "docs_entry",
        "landing_page",
        "launch_checklist",
        "outreach_sequence",
        "pilot_conversion",
        "pipeline",
        "positioning",
        "public_assets",
        "report",
        "report_gallery",
        "runtime_store",
        "sales_call",
    )
    checks.extend(
        _file_check(repo_root, f"module {module}", f"compat/codetrials/market/{module}.py")
        for module in modules
    )

    docs = (
        ("integration map", "docs/engineering/v3.1-public-launch-surface-readiness.md"),
        ("public launch guide", "docs/market/public-launch-surface.md"),
        ("landing page guide", "docs/market/landing-page-guide.md"),
        ("demo site guide", "docs/market/demo-site-guide.md"),
        ("founder-led pipeline", "docs/market/founder-led-sales-pipeline.md"),
        ("demo request schema", "docs/market/demo-request-schema.md"),
        ("sales call workflow", "docs/market/sales-call-workflow.md"),
        ("pilot conversion workflow", "docs/market/pilot-conversion-workflow.md"),
        ("public asset validation", "docs/market/public-asset-validation.md"),
        ("launch checklist", "docs/market/launch-checklist.md"),
        ("privacy boundaries", "docs/security/market-privacy-boundaries.md"),
        ("README", "README.md"),
        ("CHANGELOG", "CHANGELOG.md"),
    )
    checks.extend(_file_check(repo_root, name, relative) for name, relative in docs)

    test_names = (
        "analytics",
        "api",
        "benchmark",
        "config",
        "dashboard",
        "demo_pack",
        "demo_request",
        "demo_site",
        "docs",
        "docs_entry",
        "integration_map",
        "landing_page",
        "launch_checklist",
        "outreach_sequence",
        "pilot_conversion",
        "pipeline",
        "positioning",
        "public_assets",
        "report",
        "report_gallery",
        "runtime_cli",
        "sales_call",
        "sdk",
    )
    checks.extend(
        _file_check(repo_root, f"{name} tests", f"tests/test_market_{name}.py")
        for name in test_names
    )

    checks.extend(
        (
            _contains_check(repo_root, "ruff check", "pyproject.toml", ("[tool.ruff]",)),
            _contains_check(repo_root, "pyright check", "pyproject.toml", ("[tool.pyright]",)),
            _contains_check(
                repo_root,
                "pytest check",
                "pyproject.toml",
                ("[tool.pytest.ini_options]",),
            ),
            _contains_check(
                repo_root,
                "market command group smoke test",
                "compat/codetrials/cli.py",
                (
                    "@market_app.command(\"init\")",
                    "@market_positioning_app.command(\"generate\")",
                    "@market_benchmark_app.command(\"run\")",
                    "@v3_1_app.command(\"readiness\")",
                ),
            ),
        )
    )

    checks.append(_release_check(repo_root))
    checks.append(_benchmark_suite_check())
    checks.append(_launch_readiness_benchmark_check())
    checks.append(_demo_pack_check())
    checks.append(_public_asset_validation_check())
    checks.append(_fake_claim_rejection_check())
    checks.append(_redaction_boundary_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_public_site_check())
    checks.append(_optional_real_customer_pipeline_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "market: release check",
            "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("market: release check", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.market.benchmark_suite import run_benchmark

        cases = run_benchmark("all")
        matched = sum(1 for case in cases if case.matched)
        ok = bool(cases) and matched == len(cases)
        return ReadinessCheck(
            "market: benchmark suite",
            "ok" if ok else "fail",
            f"{matched}/{len(cases)} scenarios matched",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("market: benchmark suite", "fail", f"could not run: {error}")


def _launch_readiness_benchmark_check() -> ReadinessCheck:
    try:
        from codetrials.market.benchmark_suite import run_benchmark

        cases = run_benchmark("launch-readiness-mvp")
        matched = sum(1 for case in cases if case.matched)
        ok = bool(cases) and matched == len(cases)
        return ReadinessCheck(
            "market: launch readiness benchmark",
            "ok" if ok else "fail",
            f"{matched}/{len(cases)} scenarios matched",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "market: launch readiness benchmark",
            "fail",
            f"could not run: {error}",
        )


def _demo_pack_check() -> ReadinessCheck:
    try:
        from codetrials.market.demo_pack import MARKET_DEMO_PACK_FILES, generate_market_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-market-demo-") as temp:
            out = generate_market_demo_pack(Path(temp) / "market-demo")
            missing = [
                relative for relative in MARKET_DEMO_PACK_FILES if not (out / relative).is_file()
            ]
        ok = not missing
        return ReadinessCheck(
            "market: demo pack generation",
            "ok" if ok else "fail",
            "market demo pack generated" if ok else f"missing files: {missing}",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("market: demo pack generation", "fail", f"could not run: {error}")


def _public_asset_validation_check() -> ReadinessCheck:
    try:
        from codetrials.market.public_assets import validate_public_assets

        with tempfile.TemporaryDirectory(prefix="codetrials-market-public-assets-") as temp:
            asset = Path(temp) / "safe.md"
            asset.write_text(
                "# local_demo public asset\n\n"
                "Sample assessment copy with no private buyer data, no customer logos, "
                "and no revenue claims.\n",
                encoding="utf-8",
            )
            report = validate_public_assets(asset)
        ok = not report.issues
        return ReadinessCheck(
            "market: public asset validation",
            "ok" if ok else "fail",
            "safe source-free sample asset passes validation"
            if ok
            else f"{len(report.issues)} issue(s) detected",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "market: public asset validation",
            "fail",
            f"could not run: {error}",
        )


def _fake_claim_rejection_check() -> ReadinessCheck:
    try:
        from codetrials.market.public_assets import validate_public_assets

        with tempfile.TemporaryDirectory(prefix="codetrials-market-bad-asset-") as temp:
            asset = Path(temp) / "bad-public-asset.md"
            asset.write_text(
                "local_demo customers include SampleCo\n"
                "revenue doubled\n"
                "Contact buyer@example.invalid\n",
                encoding="utf-8",
            )
            report = validate_public_assets(asset)
        categories = {issue.category for issue in report.issues}
        ok = {"fake_customer", "fake_revenue", "email"} <= categories
        return ReadinessCheck(
            "market: fake claim rejection tests",
            "ok" if ok else "fail",
            f"{len(report.issues)} rejection marker(s) detected",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "market: fake claim rejection tests",
            "fail",
            f"could not run: {error}",
        )


def _redaction_boundary_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/market/demo_pack.py",
        "compat/codetrials/market/public_assets.py",
        "docs/security/market-privacy-boundaries.md",
        "tests/test_market_public_assets.py",
        "tests/test_market_demo_pack.py",
    )
    text = "\n".join(
        (repo_root / relative).read_text(encoding="utf-8", errors="ignore")
        for relative in paths
        if (repo_root / relative).is_file()
    )
    needles = ("source-free", "local_demo", "secret")
    missing = [needle for needle in needles if needle not in text]
    ok = not missing
    return ReadinessCheck(
        "market: redaction tests",
        "ok" if ok else "fail",
        "source-free privacy and secret-boundary assertions present"
        if ok
        else f"missing markers: {missing}",
    )


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = (
        "Public Launch Surface",
        "codetrials market demo-pack",
        "codetrials v3.1 readiness",
    )
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "market: README",
        "ok" if ok else "fail",
        "v3.1 Public Launch Surface documented" if ok else f"missing markers: {missing}",
    )


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    needles = ("Public Launch Surface", "codetrials market demo-pack", "codetrials v3.1 readiness")
    missing = [needle for needle in needles if needle not in text]
    ok = changelog.is_file() and not missing
    return ReadinessCheck(
        "market: changelog",
        "ok" if ok else "fail",
        "milestone documented" if ok else f"missing markers: {missing}",
    )


def _optional_public_site_check() -> ReadinessCheck:
    return ReadinessCheck(
        "market: hosted public site (optional)",
        "warn",
        "v3.1 generates source-free public assets locally; hosting is intentionally out of scope",
    )


def _optional_real_customer_pipeline_check() -> ReadinessCheck:
    return ReadinessCheck(
        "market: real buyer pipeline (optional)",
        "warn",
        "pipeline artifacts are category-only templates until real buyers opt into a pilot "
        "workflow",
    )


def v3_1_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    """Summarize v3.1 readiness checks."""

    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v3_1_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    """Render v3.1 readiness Markdown."""

    summary = v3_1_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.1 readiness (Public Launch Surface)",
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
    lines.extend(
        (
            "",
            "Reports contain only local paths, public-safe details, and `local_demo` "
            "fixture labels.",
        )
    )
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    """Write JSON, Markdown, and HTML v3.1 readiness reports."""

    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_1_readiness_summary(checks)
    payload = {
        "milestone": "v3.1",
        "name": "Public Launch Surface",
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
    }
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (directory / f"{REPORT_STEM}.md").write_text(
        v3_1_readiness_markdown(checks),
        encoding="utf-8",
    )
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td><td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td>"
        "</tr>"
        for check in checks
    )
    (directory / f"{REPORT_STEM}.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v3.1 Public Launch Surface readiness</title></head><body>"
        "<h1>CodeTrials v3.1 readiness</h1>"
        "<p>Public Launch Surface</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free readiness report generated from local checks.</em></p>"
        "</body></html>\n",
        encoding="utf-8",
    )
    return directory
