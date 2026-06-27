"""v1.2 readiness for the Agent Change Verification Standard milestone."""

from __future__ import annotations

from pathlib import Path

from codetrials.release.v1 import ReadinessCheck, readiness_summary


def _present(repo_root: Path, relative: str) -> bool:
    return (repo_root / relative).exists()


def v1_2_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []
    required = (
        ("ACV standard docs", "docs/agent-change-standard.md"),
        ("ACV package model", "src/codetrials/standard/agent_change.py"),
        ("external verifier", "src/codetrials/standard/verifier.py"),
        ("public verifier tests", "tests/test_verify_standard.py"),
        ("standard tests", "tests/test_standard.py"),
        ("PR Firewall", "src/codetrials/control_plane/firewall.py"),
        ("policy compiler tests", "tests/test_policy_compiler.py"),
        ("badge and registry tests", "tests/test_badge.py"),
        ("Trust Index docs", "docs/trust-index.md"),
        ("standard website generator", "src/codetrials/site/generate.py"),
        ("demo pack generator", "src/codetrials/demo_pack.py"),
    )
    for name, relative in required:
        ok = _present(repo_root, relative)
        checks.append(
            ReadinessCheck(
                name,
                "ok" if ok else "fail",
                f"{relative} present" if ok else f"{relative} missing",
            )
        )
    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    has_changelog = "Agent Change Verification Standard" in text and "Trust Index v2" in text
    checks.append(
        ReadinessCheck(
            "changelog",
            "ok" if has_changelog else "fail",
            "standard milestone documented" if has_changelog else "standard milestone missing",
        )
    )
    docs = repo_root / "docs" / "trust-index.md"
    docs_text = docs.read_text(encoding="utf-8") if docs.is_file() else ""
    has_v2_docs = "trust-index v2 build" in docs_text and "unknown" in docs_text
    checks.append(
        ReadinessCheck(
            "Trust Index v2 docs",
            "ok" if has_v2_docs else "fail",
            "v2 dimensions and commands documented" if has_v2_docs else "v2 docs missing",
        )
    )
    return checks


def v1_2_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def v1_2_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = v1_2_readiness_summary(checks)
    lines = [
        "# CodeTrials v1.2 readiness",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
    ]
    lines += [f"- [{c.status}] {c.name}: {c.detail}" for c in checks]
    lines.append("")
    return "\n".join(lines)
