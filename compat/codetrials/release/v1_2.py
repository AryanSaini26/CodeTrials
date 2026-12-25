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
        ("ACV package model", "compat/codetrials/standard/agent_change.py"),
        ("external verifier", "compat/codetrials/standard/verifier.py"),
        ("public verifier tests", "tests/test_verify_standard.py"),
        ("standard tests", "tests/test_standard.py"),
        ("PR Firewall", "compat/codetrials/control_plane/firewall.py"),
        ("policy compiler tests", "tests/test_policy_compiler.py"),
        ("badge and registry tests", "tests/test_badge.py"),
        ("Trust Index docs", "docs/trust-index.md"),
        ("standard website generator", "compat/codetrials/site/generate.py"),
        ("demo pack generator", "compat/codetrials/demo_pack.py"),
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
    checks += context_firewall_checks(repo_root)
    return checks


def context_firewall_checks(repo_root: Path) -> list[ReadinessCheck]:
    """Readiness checks for the Zero-Trust Agent Context Firewall."""
    checks: list[ReadinessCheck] = []
    required = (
        ("context model", "compat/codetrials/context_firewall/model.py"),
        ("context intake", "compat/codetrials/context_firewall/intake.py"),
        ("context classifier", "compat/codetrials/context_firewall/classifier.py"),
        ("provenance graph", "compat/codetrials/context_firewall/graph.py"),
        ("influence analyzer", "compat/codetrials/context_firewall/influence.py"),
        ("tool inventory", "compat/codetrials/context_firewall/tools.py"),
        ("tool attestation", "compat/codetrials/context_firewall/tool_attestation.py"),
        ("tool policy compiler", "compat/codetrials/context_firewall/tool_policy.py"),
        ("action gate", "compat/codetrials/context_firewall/gate.py"),
        ("context proof", "compat/codetrials/context_firewall/proof.py"),
        ("attack packs", "compat/codetrials/context_firewall/attacks.py"),
        ("MCP detector", "compat/codetrials/context_firewall/mcp.py"),
        ("data-flow guard", "compat/codetrials/context_firewall/data_flow.py"),
        ("memory guard", "compat/codetrials/context_firewall/memory.py"),
        ("context approvals", "compat/codetrials/context_firewall/approvals.py"),
        ("intelligence link", "compat/codetrials/context_firewall/intelligence_link.py"),
        ("context API", "compat/codetrials/context_firewall/api.py"),
        ("context metrics", "compat/codetrials/context_firewall/metrics.py"),
        ("context benchmark", "compat/codetrials/context_firewall/benchmark.py"),
        ("context demo lab", "compat/codetrials/context_firewall/demo.py"),
        ("Python context SDK", "sdk/python/codetrials_context/__init__.py"),
        ("TypeScript context SDK", "sdk/typescript/src/context.ts"),
        ("threat model", "docs/security/context-firewall-threat-model.md"),
        ("MCP poisoning doc", "docs/security/mcp-tool-poisoning.md"),
        ("provenance graph doc", "docs/security/context-provenance-graph.md"),
        ("influence analysis doc", "docs/security/influence-analysis.md"),
        ("context proof doc", "docs/security/context-proof-format.md"),
        ("redaction doc", "docs/security/context-redaction-boundaries.md"),
        ("architecture doc", "docs/architecture/zero-trust-agent-context-firewall.md"),
        ("demo script", "docs/demo/context-firewall-demo-script.md"),
        ("integration map", "docs/engineering/v1.2-context-firewall-integration-map.md"),
    )
    for name, relative in required:
        ok = _present(repo_root, relative)
        checks.append(ReadinessCheck(
            f"CF: {name}", "ok" if ok else "fail",
            f"{relative} present" if ok else f"{relative} missing",
        ))

    # Functional smoke: the attack and demo suites fully defend.
    checks.append(_attack_suite_check())
    checks.append(_demo_suite_check())

    changelog = repo_root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.is_file() else ""
    cf_documented = "Context Firewall" in text or "context-firewall" in text
    checks.append(ReadinessCheck(
        "CF: changelog", "ok" if cf_documented else "fail",
        "Context Firewall documented" if cf_documented else "Context Firewall missing",
    ))
    return checks


def _attack_suite_check() -> ReadinessCheck:
    try:
        from codetrials.context_firewall.attacks import run_all_attacks

        results = run_all_attacks()
        passed = sum(1 for r in results if r.passed)
        ok = passed == len(results) and results
        return ReadinessCheck(
            "CF: attack suite", "ok" if ok else "fail",
            f"{passed}/{len(results)} attack packs defended",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("CF: attack suite", "fail", f"could not run: {error}")


def _demo_suite_check() -> ReadinessCheck:
    try:
        from codetrials.context_firewall.demo import run_all_demos

        results = run_all_demos()
        passed = sum(1 for r in results if r.passed)
        ok = passed == len(results) and results
        return ReadinessCheck(
            "CF: demo lab", "ok" if ok else "fail",
            f"{passed}/{len(results)} demos match expectation",
        )
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck("CF: demo lab", "fail", f"could not run: {error}")


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    """Write JSON/Markdown/HTML readiness reports under .codetrials/readiness/."""
    import json

    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = v1_2_readiness_summary(checks)
    (directory / "v1.2-context-firewall-readiness.json").write_text(
        json.dumps({"summary": summary,
                    "checks": [{"name": c.name, "status": c.status, "detail": c.detail}
                               for c in checks]}, indent=2) + "\n",
        encoding="utf-8",
    )
    (directory / "v1.2-context-firewall-readiness.md").write_text(
        v1_2_readiness_markdown(checks), encoding="utf-8",
    )
    rows = "".join(
        f"<tr><td>{c.name}</td><td>{c.status}</td><td>{c.detail}</td></tr>" for c in checks
    )
    (directory / "v1.2-context-firewall-readiness.html").write_text(
        "<!doctype html><html><head><meta charset='utf-8'><title>v1.2 readiness</title>"
        f"</head><body><h1>CodeTrials v1.2 readiness</h1><p>ok {summary['ok']} · "
        f"warn {summary['warn']} · fail {summary['fail']}</p>"
        f"<table border='1' cellpadding='6'>{rows}</table></body></html>\n",
        encoding="utf-8",
    )
    return directory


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
