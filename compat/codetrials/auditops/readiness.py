"""v4.6 AuditOps readiness checks."""

from __future__ import annotations

import html
import json
from collections.abc import Callable
from pathlib import Path
from typing import cast

from codetrials.auditops.commercial import (
    AuditOpsCommercialEvidence,
    authority_boundary,
    evaluate_commercial_state,
)
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "v4.6-auditops-readiness"

_MODULES: tuple[str, ...] = (
    "__init__.py",
    "models.py",
    "reasons.py",
    "privacy.py",
    "commercial.py",
    "storage.py",
    "readiness.py",
    "engagements/__init__.py",
    "engagements/schema.py",
    "capabilities/__init__.py",
    "capabilities/model.py",
    "capabilities/applicability.py",
    "frameworks/__init__.py",
    "frameworks/registry.py",
    "frameworks/updates.py",
    "plans/__init__.py",
    "plans/schema.py",
    "plans/compiler.py",
    "execution/__init__.py",
    "execution/results.py",
    "execution/orchestrator.py",
    "review/__init__.py",
    "review/sampling.py",
    "review/reviewers.py",
    "findings/__init__.py",
    "findings/workflow.py",
    "cycles/__init__.py",
    "cycles/workflow.py",
    "records/__init__.py",
    "records/workflow.py",
    "workspaces/__init__.py",
    "workspaces/workflow.py",
    "underwriting/__init__.py",
    "underwriting/workflow.py",
    "testing/__init__.py",
    "testing/workflow.py",
    "surfaces.py",
    "api.py",
    "dashboard.py",
    "sdk.py",
)

_DOCS: tuple[str, ...] = (
    "docs/v4.6/integration-map.md",
    "docs/v4.6/product-rfc.md",
    "docs/v4.6/architecture.md",
    "docs/v4.6/audit-boundaries.md",
    "docs/v4.6/engagement-model.md",
    "docs/v4.6/capability-scoping.md",
    "docs/v4.6/test-plan-model.md",
    "docs/v4.6/technical-testing-record.md",
    "docs/v4.6/reviewer-independence.md",
    "docs/v4.6/evidence-sampling.md",
    "docs/v4.6/findings-remediation.md",
    "docs/v4.6/quarterly-testing.md",
    "docs/v4.6/partner-workspace.md",
    "docs/v4.6/buyer-verification.md",
    "docs/v4.6/underwriting-export.md",
    "docs/v4.6/threat-model.md",
    "docs/v4.6/privacy-boundaries.md",
    "docs/v4.6/commercial-model.md",
    "docs/v4.6/pilot-plan.md",
    "docs/v4.6/demo-script.md",
    "docs/v4.6/limitations.md",
    "docs/v4.6/implementation-plan.md",
    "docs/v4.6/progress.md",
    "docs/v4.6/migration-v4.5-to-v4.6.md",
    "docs/commercial/agent-readiness-assessment.md",
    "docs/commercial/auditops-vendor-workspace.md",
    "docs/commercial/auditor-partner-workspace.md",
    "docs/commercial/enterprise-continuous-testing.md",
    "docs/security/audit-evidence-boundaries.md",
    "docs/security/test-environment-isolation.md",
    "docs/security/reviewer-access-model.md",
    "docs/security/audit-data-deletion.md",
)


def auditops_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return v4.6 technical and human-evidence readiness checks."""

    checks: list[ReadinessCheck] = []
    for module in _MODULES:
        checks.append(
            _file_check(
                repo_root,
                "technical",
                f"module {module}",
                f"compat/codetrials/auditops/{module}",
            )
        )
    for doc in _DOCS:
        checks.append(_file_check(repo_root, "technical", f"doc {Path(doc).name}", doc))
    checks.extend(
        (
            _file_check(
                repo_root,
                "technical",
                "AuditOps foundation tests",
                "tests/test_auditops_foundation.py",
            ),
            _contains_check(
                repo_root,
                "technical",
                "CLI namespace",
                "compat/codetrials/cli.py",
                ("auditops_app", "v4_6_app"),
            ),
            _contains_check(
                repo_root,
                "technical",
                "changelog",
                "CHANGELOG.md",
                ("Agent Assurance AuditOps",),
            ),
            _call_check("authority boundary", _authority_boundary_check),
            _call_check("commercial state gate", _commercial_state_check),
            _call_check("privacy guard", _privacy_check),
        )
    )
    commercial = evaluate_commercial_state(
        load_observed_commercial(repo_root) or AuditOpsCommercialEvidence()
    )
    checks.append(
        ReadinessCheck(
            "commercial (human): AuditOps observed evidence",
            "ok" if commercial.state != "fixture_research" else "warn",
            f"state {commercial.state}; {commercial.next_human_action}",
        )
    )
    return checks


def load_observed_commercial(repo_root: Path) -> AuditOpsCommercialEvidence | None:
    """Load source-free observed AuditOps commercial evidence if privately recorded."""

    path = repo_root / ".codetrials" / "auditops" / "private" / "commercial-evidence.json"
    if not path.is_file():
        return None
    raw: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return None
    raw_mapping = cast("dict[str, object]", raw)
    public_keys: dict[str, object] = {}
    for key in AuditOpsCommercialEvidence.model_fields:
        if key in raw_mapping:
            public_keys[key] = raw_mapping[key]
    return AuditOpsCommercialEvidence.model_validate(public_keys)


def overall_status(repo_root: Path, checks: list[ReadinessCheck]) -> str:
    """Return readiness status without treating technical completion as commercial proof."""

    technical = [check for check in checks if check.name.startswith("technical:")]
    if any(check.status == "fail" for check in technical):
        return "technically_incomplete"
    state = evaluate_commercial_state(
        load_observed_commercial(repo_root) or AuditOpsCommercialEvidence()
    )
    if state.state == "paid_readiness_assessment":
        return "paid_assessment_active"
    return state.state


def auditops_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def auditops_readiness_markdown(repo_root: Path, checks: list[ReadinessCheck]) -> str:
    summary = auditops_readiness_summary(checks)
    status = overall_status(repo_root, checks)
    lines = [
        "# CodeTrials v4.6 AuditOps readiness",
        "",
        f"**Overall state:** `{status}`",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · fail {summary['fail']}",
        "",
        "| Check | Status | Required | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for check in checks:
        required = "no" if _is_optional(check) else "yes"
        lines.append(
            f"| {check.name} | {check.status} | {required} | {check.detail.replace('|', '/')} |"
        )
    lines.extend(
        (
            "",
            "Technical readiness is not certification, accreditation, an audit opinion, or an "
            "insurance decision. Commercial proof requires real partner/vendor evidence.",
        )
    )
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    """Write source-free JSON, Markdown, and HTML readiness reports."""

    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = auditops_readiness_summary(checks)
    status = overall_status(repo_root, checks)
    payload: dict[str, object] = {
        "schema_version": "4.6",
        "milestone": "v4.6",
        "name": "Agent Assurance AuditOps + Continuous Technical Testing",
        "overall_state": status,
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
        "privacy": "source-free AuditOps readiness; private audit material stays local",
    }
    assert_auditops_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    markdown = auditops_readiness_markdown(repo_root, checks)
    assert_auditops_public_artifact(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td><td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td></tr>"
        for check in checks
    )
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>v4.6 AuditOps readiness</title></head><body>"
        f"<h1>CodeTrials v4.6 readiness</h1><p>Overall state: {html.escape(status)}</p>"
        "<p>Technical readiness is separate from commercial proof and audit authority.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    assert_auditops_public_artifact(document, source=f"{REPORT_STEM}.html")
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory


def _is_optional(check: ReadinessCheck) -> bool:
    return "(human)" in check.name or "(optional)" in check.name


def _file_check(repo_root: Path, section: str, name: str, relative: str) -> ReadinessCheck:
    ok = (repo_root / relative).is_file()
    return ReadinessCheck(
        f"{section}: {name}",
        "ok" if ok else "fail",
        f"{relative} present" if ok else f"{relative} missing",
    )


def _contains_check(
    repo_root: Path,
    section: str,
    name: str,
    relative: str,
    needles: tuple[str, ...],
) -> ReadinessCheck:
    path = repo_root / relative
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    missing = [needle for needle in needles if needle not in text]
    ok = path.is_file() and not missing
    return ReadinessCheck(
        f"{section}: {name}",
        "ok" if ok else "fail",
        f"{relative} contains required markers"
        if ok
        else f"{relative} missing {', '.join(missing)}",
    )


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"technical: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"technical: {name}", "ok", detail)


def _authority_boundary_check() -> str:
    boundary = authority_boundary()
    must_not_do = cast("list[str]", boundary["must_not_do"])
    if "issue_certifications" not in must_not_do:
        raise ValueError("certification boundary missing")
    return "authority boundary rejects certification, audit-opinion, and insurance overclaims"


def _commercial_state_check() -> str:
    result = evaluate_commercial_state(AuditOpsCommercialEvidence())
    if result.state != "fixture_research":
        raise ValueError("empty commercial evidence advanced beyond fixture research")
    return "empty observed evidence remains fixture_research"


def _privacy_check() -> str:
    assert_auditops_public_artifact(
        {
            "schema_version": "4.6",
            "engagement_id": "eng-001",
            "result_status": "not_tested",
            "reason_codes": ["AUDITOPS_REVIEWER_MISSING"],
        },
        source="safe.json",
    )
    try:
        assert_auditops_public_artifact({"claim": "AIUC-1 certified"}, source="bad.json")
    except ValueError:
        return "privacy guard rejects authority overclaims"
    raise ValueError("privacy guard accepted certification overclaim")
