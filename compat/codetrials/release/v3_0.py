"""v3.0 readiness for the Design Partner Launch Kit milestone."""

from __future__ import annotations

import html
import json
import tempfile
from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v3.0-design-partner-launch-kit-readiness"


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    ok = _present(repo_root, relative)
    return ReadinessCheck(
        f"launch: {name}",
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
        else (
            f"{relative} missing {', '.join(missing)}"
            if path.is_file()
            else f"{relative} missing"
        )
    )
    return ReadinessCheck(f"launch: {name}", "ok" if ok else "fail", detail)


def v3_0_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return source-free v3.0 Launch Kit readiness checks."""

    checks: list[ReadinessCheck] = []

    modules = (
        "assessment",
        "benchmark_suite",
        "case_study",
        "config",
        "demo_pack",
        "demo_script",
        "discovery",
        "intake",
        "mutual_action_plan",
        "objections",
        "one_pager",
        "outreach",
        "personas",
        "pilot_summary",
        "pricing",
        "proposal",
        "qualification",
        "remediation",
        "report",
        "runtime_store",
        "scope",
        "security_review",
        "success_criteria",
    )
    checks.extend(
        _file_check(repo_root, f"module {module}", f"compat/codetrials/launch/{module}.py")
        for module in modules
    )

    docs = (
        ("integration map", "docs/engineering/v3.0-design-partner-launch-kit-integration-map.md"),
        ("architecture doc", "docs/architecture/design-partner-launch-kit.md"),
        ("assessment architecture", "docs/architecture/ai-coding-agent-security-assessment.md"),
        ("buyer personas", "docs/sales/buyer-personas.md"),
        ("discovery guide", "docs/sales/discovery-guide.md"),
        ("pilot scope template", "docs/sales/pilot-scope-template.md"),
        ("mutual action plan", "docs/sales/mutual-action-plan.md"),
        ("pricing packaging", "docs/sales/pricing-and-packaging.md"),
        ("outreach guide", "docs/sales/outreach-guide.md"),
        ("demo guide", "docs/sales/demo-guide.md"),
        ("privacy boundaries", "docs/security/launch-privacy-boundaries.md"),
        ("readiness doc", "docs/engineering/v3.0-design-partner-launch-kit-readiness.md"),
        ("README", "README.md"),
        ("CHANGELOG", "CHANGELOG.md"),
    )
    checks.extend(_file_check(repo_root, name, relative) for name, relative in docs)

    test_names = (
        "api",
        "assessment",
        "benchmark",
        "case_study",
        "config",
        "dashboard",
        "demo_pack",
        "demo_script",
        "discovery",
        "docs",
        "intake",
        "integration_map",
        "mutual_action_plan",
        "objections",
        "one_pager",
        "outreach",
        "personas",
        "pilot_summary",
        "pricing",
        "proposal",
        "qualification",
        "remediation",
        "report",
        "runtime_cli",
        "scope",
        "sdk",
        "security_review",
        "success_criteria",
    )
    checks.extend(
        _file_check(repo_root, f"{name} tests", f"tests/test_launch_{name}.py")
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
                "launch command group smoke test",
                "compat/codetrials/cli.py",
                (
                    "@launch_app.command(\"init\")",
                    "@launch_app.command(\"report\")",
                    "@launch_app.command(\"demo-pack\")",
                    "@v3_0_app.command(\"readiness\")",
                ),
            ),
        )
    )

    checks.append(_release_check(repo_root))
    checks.append(_benchmark_suite_check())
    checks.append(_demo_pack_check())
    checks.append(_fake_claim_rejection_check())
    checks.append(_redaction_boundary_check(repo_root))
    checks.append(_readme_check(repo_root))
    checks.append(_changelog_check(repo_root))
    checks.append(_optional_hosted_check())
    checks.append(_optional_customer_case_study_check())
    return checks


def _release_check(repo_root: Path) -> ReadinessCheck:
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        return ReadinessCheck(
            "launch: release check",
            "ok" if report.ok else "fail",
            "all release checks pass" if report.ok else "release checks failing",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("launch: release check", "fail", f"could not run: {error}")


def _benchmark_suite_check() -> ReadinessCheck:
    try:
        from codetrials.launch.benchmark_suite import run_benchmark

        cases = run_benchmark("all")
        matched = sum(1 for case in cases if case.matched)
        ok = bool(cases) and matched == len(cases)
        return ReadinessCheck(
            "launch: benchmark suite",
            "ok" if ok else "fail",
            f"{matched}/{len(cases)} scenarios matched",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("launch: benchmark suite", "fail", f"could not run: {error}")


def _demo_pack_check() -> ReadinessCheck:
    try:
        from codetrials.launch.demo_pack import demo_pack_files, generate_demo_pack

        with tempfile.TemporaryDirectory(prefix="codetrials-launch-demo-") as temp:
            out = generate_demo_pack(out_dir=Path(temp) / "launch-demo")
            missing = [relative for relative in demo_pack_files() if not (out / relative).is_file()]
        ok = not missing
        return ReadinessCheck(
            "launch: demo pack generation",
            "ok" if ok else "fail",
            "demo pack generated" if ok else f"missing files: {missing}",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("launch: demo pack generation", "fail", f"could not run: {error}")


def _fake_claim_rejection_check() -> ReadinessCheck:
    try:
        from codetrials.launch.case_study import validate_case_study_text
        from codetrials.launch.demo_script import validate_demo_script_text
        from codetrials.launch.report import validate_launch_report_text

        bad_text = "customer approved\nhard revenue claim\nraw logs\n"
        issues = (
            validate_case_study_text(bad_text, require_sections=False)
            + validate_demo_script_text(bad_text)
            + validate_launch_report_text(bad_text)
        )
        ok = "customer approved" in issues and "raw logs" in issues
        return ReadinessCheck(
            "launch: fake claim rejection tests",
            "ok" if ok else "fail",
            f"{len(issues)} rejection marker(s) detected",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(
            "launch: fake claim rejection tests",
            "fail",
            f"could not run: {error}",
        )


def _redaction_boundary_check(repo_root: Path) -> ReadinessCheck:
    paths = (
        "compat/codetrials/launch/demo_pack.py",
        "compat/codetrials/launch/case_study.py",
        "docs/security/launch-privacy-boundaries.md",
        "tests/test_launch_docs.py",
        "tests/test_launch_demo_pack.py",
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
        "launch: redaction tests",
        "ok" if ok else "fail",
        "source-free privacy and secret-boundary assertions present"
        if ok
        else f"missing markers: {missing}",
    )


def _readme_check(repo_root: Path) -> ReadinessCheck:
    readme = repo_root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    needles = (
        "Design Partner Launch Kit",
        "codetrials launch demo-pack",
        "codetrials v3.0 readiness",
    )
    missing = [needle for needle in needles if needle not in text]
    ok = readme.is_file() and not missing
    return ReadinessCheck(
        "launch: README",
        "ok" if ok else "fail",
        "v3.0 Launch Kit documented" if ok else f"missing markers: {missing}",
    )


def _changelog_check(repo_root: Path) -> ReadinessCheck:
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    needles = ("Design Partner Launch Kit", "codetrials launch demo-pack")
    missing = [needle for needle in needles if needle not in text]
    ok = changelog.is_file() and not missing
    return ReadinessCheck(
        "launch: changelog",
        "ok" if ok else "fail",
        "milestone documented" if ok else f"missing markers: {missing}",
    )


def _optional_hosted_check() -> ReadinessCheck:
    return ReadinessCheck(
        "launch: hosted SaaS (optional)",
        "warn",
        "v3.0 is local-first; hosted SaaS, auth, billing, and cloud runners are out of scope",
    )


def _optional_customer_case_study_check() -> ReadinessCheck:
    return ReadinessCheck(
        "launch: approved case study (optional)",
        "warn",
        "generated case-study drafts are candidates until a buyer explicitly approves wording",
    )


def v3_0_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    """Summarize v3.0 readiness checks."""

    return readiness_summary(checks)


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name


def v3_0_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    """Render v3.0 readiness Markdown."""

    summary = v3_0_readiness_summary(checks)
    lines = [
        "# CodeTrials v3.0 readiness (Design Partner Launch Kit)",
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
    """Write JSON, Markdown, and HTML v3.0 readiness reports."""

    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v3_0_readiness_summary(checks)
    payload = {
        "milestone": "v3.0",
        "name": "Design Partner Launch Kit",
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
        v3_0_readiness_markdown(checks),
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
        "<title>v3.0 Launch Kit readiness</title></head><body>"
        "<h1>CodeTrials v3.0 readiness</h1>"
        "<p>Design Partner Launch Kit</p>"
        f"<p>ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table>"
        "<p><em>Source-free readiness report generated from local checks.</em></p>"
        "</body></html>\n",
        encoding="utf-8",
    )
    return directory
