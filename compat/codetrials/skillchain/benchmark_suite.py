"""Deterministic Skillchain benchmark suite (Phase 29).

Runs named package-trust scenarios offline and checks the expected Skillchain signal (a conformance/
scan/compatibility/sandbox status, an install decision, or a signature/revocation/advisory outcome).
Fixtures are safe and synthetic; reports are labeled demo/local and carry no forbidden data.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from codetrials.skillchain.advisory import create_advisory, revoke_version, save_advisory
from codetrials.skillchain.conformance import check_conformance
from codetrials.skillchain.demo_fixture import SkillchainDemoFixture, build_demo_fixture
from codetrials.skillchain.package import LoadedPackage
from codetrials.skillchain.provenance import sign_package, verify_package
from codetrials.skillchain.skill_md import create_package_from_skill

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "verified-playbook-package",
    "skill-md-import",
    "nonconformant-skill",
    "unsafe-permission",
    "secret-pattern-detected",
    "dangerous-command-detected",
    "mcp-tool-risk",
    "incompatible-repo",
    "sandbox-validation-fail",
    "signature-invalid",
    "revoked-version-blocked",
    "advisory-update-required",
    "install-allowed",
    "install-requires-approval",
    "install-blocked",
)


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched, "detail": self.detail}


def _fixture(scenario: str) -> SkillchainDemoFixture:
    return build_demo_fixture(scenario)


def _nonconformant_package() -> LoadedPackage:
    # A SKILL.md with no frontmatter (require_frontmatter=False) is nonconformant.
    return create_package_from_skill(
        "# no frontmatter skill\n\njust a body\n",
        name="nonconformant-skill", require_frontmatter=False)


def _signature_invalid() -> bool:
    from dataclasses import replace

    fixture = _fixture("verified-playbook-registry")
    signature = sign_package(fixture.package)
    tampered = replace(fixture.package,
                       content={"playbook.yaml": fixture.package.content["playbook.yaml"] + "\n#x"})
    result = verify_package(tampered, signature)
    return not result["verified"]


def _revoked_blocked() -> bool:
    import tempfile

    from codetrials.skillchain.advisory import is_revoked

    repo = Path(tempfile.mkdtemp(prefix="ct-skillchain-rev-"))
    from codetrials.skillchain.store import init_layout, save_record

    init_layout(repo)
    revocation = revoke_version(package="billing-limits", version="1.0.0",
                                reason="unsafe-permission", confirm=True)
    save_record(repo, "revocations", revocation.revocation_id, revocation.to_dict())
    return is_revoked(repo, "billing-limits", "1.0.0")


def _advisory_active() -> bool:
    import tempfile

    repo = Path(tempfile.mkdtemp(prefix="ct-skillchain-adv-"))
    from codetrials.skillchain.advisory import active_advisory
    from codetrials.skillchain.store import init_layout

    init_layout(repo)
    advisory = create_advisory(package="billing-limits", reason="unsafe-permission")
    save_advisory(repo, advisory)
    return active_advisory(repo, "billing-limits") is not None


_EXPECT: dict[str, Callable[[], tuple[bool, str]]] = {
    "verified-playbook-package": lambda: (
        _fixture("verified-playbook-registry").artifacts.conformance["status"]
        == "package_conformant", "conformant playbook package"),
    "skill-md-import": lambda: (
        _fixture("skill-md-import").artifacts.scan["status"] == "package_scan_passed",
        "safe SKILL.md import"),
    "nonconformant-skill": lambda: (
        check_conformance(_nonconformant_package()).status == "package_nonconformant",
        "nonconformant skill detected"),
    "unsafe-permission": lambda: (
        _fixture("mcp-tool-risk-skill").artifacts.permissions["highest_risk_bucket"]
        in {"high", "critical"}, "unsafe permission detected"),
    "secret-pattern-detected": lambda: (
        _fixture("unsafe-skill-blocked").artifacts.scan["status"] == "package_scan_failed",
        "secret pattern detected"),
    "dangerous-command-detected": lambda: (
        _fixture("dangerous-command-skill").artifacts.scan["status"] == "package_scan_failed",
        "dangerous command detected"),
    "mcp-tool-risk": lambda: (
        bool(_fixture("mcp-tool-risk-skill").artifacts.tool_analysis["requires_approval"]),
        "MCP tool risk detected"),
    "incompatible-repo": lambda: (
        _fixture("incompatible-repo-install").artifacts.compatibility["compatibility_bucket"]
        == "incompatible", "incompatible repo detected"),
    "sandbox-validation-fail": lambda: (
        _fixture("unsafe-skill-blocked").artifacts.sandbox_validation["status"]
        == "package_sandbox_failed", "sandbox validation fails on risky package"),
    "signature-invalid": lambda: (_signature_invalid(), "tampered package fails signature"),
    "revoked-version-blocked": lambda: (_revoked_blocked(), "revoked version blocked"),
    "advisory-update-required": lambda: (_advisory_active(), "active advisory requires approval"),
    "install-allowed": lambda: (
        _fixture("verified-playbook-registry").artifacts.install_plan["decision"]
        == "package_install_allowed", "clean package install allowed"),
    "install-requires-approval": lambda: (
        _fixture("skill-md-import").artifacts.install_plan["decision"]
        == "package_install_requires_approval", "import requires approval"),
    "install-blocked": lambda: (
        _fixture("unsafe-skill-blocked").artifacts.install_plan["decision"]
        == "package_install_blocked", "risky package install blocked"),
}


def run_scenario(scenario: str) -> BenchmarkCase:
    if scenario not in _EXPECT:
        raise ValueError(f"unknown benchmark scenario: {scenario}")
    matched, detail = _EXPECT[scenario]()
    return BenchmarkCase(scenario=scenario, matched=matched, detail=detail)


def run_skillchain_benchmark(scenario: str = "all") -> list[BenchmarkCase]:
    if scenario == "all":
        return [run_scenario(s) for s in BENCHMARK_SCENARIOS]
    if scenario in {"package-mvp", "security-mvp", "registry-mvp"}:
        groups = {
            "package-mvp": ("verified-playbook-package", "skill-md-import", "nonconformant-skill"),
            "security-mvp": ("secret-pattern-detected", "dangerous-command-detected",
                             "mcp-tool-risk", "sandbox-validation-fail"),
            "registry-mvp": ("signature-invalid", "revoked-version-blocked",
                             "advisory-update-required", "install-blocked"),
        }
        return [run_scenario(s) for s in groups[scenario]]
    return [run_scenario(scenario)]


def benchmark_report_html(cases: list[BenchmarkCase]) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(c.scenario)}</td>"
        f"<td>{'match' if c.matched else 'MISS'}</td>"
        f"<td>{html.escape(c.detail)}</td></tr>"
        for c in cases
    ) or "<tr><td colspan='3'>No cases</td></tr>"
    passed = sum(1 for c in cases if c.matched)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Skillchain benchmark</title></head><body>"
        "<h1>Skillchain benchmark suite</h1>"
        f"<p>{passed}/{len(cases)} scenarios matched (synthetic/local demo data).</p>"
        "<table border='1' cellpadding='6'><tr><th>Scenario</th><th>Result</th>"
        f"<th>Detail</th></tr>{rows}</table>"
        "<p><em>Deterministic, local, synthetic benchmark. No production data.</em></p>"
        "</body></html>\n"
    )
