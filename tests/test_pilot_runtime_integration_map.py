from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
_DOC = _REPO / "docs/engineering/v2.7-production-pilot-runtime-integration-map.md"


def test_v2_7_integration_map_exists_and_identifies_reuse_modules() -> None:
    text = _DOC.read_text(encoding="utf-8")

    for marker in (
        "codetrials.enterprise.deploy",
        "codetrials.enterprise.github_app",
        "codetrials.enterprise.github_events",
        "codetrials.enterprise.mcp",
        "codetrials.enterprise.ci",
        "codetrials.enterprise.secrets_provider",
        "codetrials.gateway.policy",
        "codetrials.adr.telemetry",
        "codetrials.trust.evidence",
        "codetrials.redteam.report",
        "codetrials.skillchain.proof",
        "codetrials.workgraph.pilot",
        "codetrials.agentops.pilot",
        "codetrials.enterprise.audit_log",
        "codetrials.gateway.common",
        "codetrials.release.v2_6",
    ):
        assert marker in text


def test_v2_7_integration_map_documents_pilot_boundaries() -> None:
    text = _DOC.read_text(encoding="utf-8")
    normalized = " ".join(text.split())

    for marker in (
        "Live integration boundaries",
        "Telemetry architecture",
        "Privacy architecture",
        "Deployment architecture",
        "Onboarding architecture",
        "Refresh pipeline",
        "Proof and evidence flow",
        "Test strategy",
        "Minimum design-partner pilot path",
    ):
        assert marker in text
    assert "source code, secrets, prompts, raw logs, raw diffs, or customer data" in normalized


def test_v2_7_integration_map_does_not_overclaim() -> None:
    text = _DOC.read_text(encoding="utf-8").lower()

    forbidden_claims = (
        "soc 2 certified",
        "iso certified",
        "eu ai act certified",
        "production customer",
        "we auto-merge",
        "we auto-deploy",
    )
    for claim in forbidden_claims:
        assert claim not in text
