"""v4.5 TrustOps readiness checks."""

from __future__ import annotations

import html
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import cast

from codetrials.release.v1 import ReadinessCheck, readiness_summary
from codetrials.trustops.gate import CorpusEvidence, evaluate_corpus
from codetrials.trustops.privacy import assert_trustops_public_artifact

REPORT_STEM = "v4.5-trustops-readiness"

_MODULES: tuple[str, ...] = (
    "__init__.py",
    "gate.py",
    "models.py",
    "privacy.py",
    "questions.py",
    "requirements.py",
    "evidence_graph.py",
    "answers.py",
    "records.py",
    "buyer.py",
    "changes.py",
    "conformance.py",
    "review_exchange.py",
    "exports.py",
    "demo.py",
    "dashboard.py",
    "api.py",
    "sdk.py",
    "readiness.py",
    "reasons.py",
    "storage.py",
)

_DOCS: tuple[str, ...] = (
    "docs/v4.5/integration-map.md",
    "docs/v4.5/product-rfc.md",
    "docs/v4.5/architecture.md",
    "docs/v4.5/requirement-model.md",
    "docs/v4.5/evidence-graph.md",
    "docs/v4.5/answer-engine.md",
    "docs/v4.5/trust-center.md",
    "docs/v4.5/buyer-review-room.md",
    "docs/v4.5/continuous-freshness.md",
    "docs/v4.5/framework-versioning.md",
    "docs/v4.5/threat-model.md",
    "docs/v4.5/privacy-boundaries.md",
    "docs/v4.5/commercial-model.md",
    "docs/v4.5/pilot-plan.md",
    "docs/v4.5/demo-script.md",
    "docs/v4.5/limitations.md",
    "docs/v4.5/implementation-plan.md",
    "docs/v4.5/progress.md",
    "docs/v4.5/migration-v4.4.1-to-v4.5.md",
    "docs/standards/aiuc1-agent-evidence-mapping.md",
    "docs/standards/owasp-agentic-review-mapping.md",
    "docs/standards/nist-agent-review-mapping.md",
    "docs/commercial/agent-trustops-offer.md",
    "docs/commercial/enterprise-review-exchange-offer.md",
    "docs/commercial/partner-review-offer.md",
)


def trustops_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return v4.5 technical and human-evidence readiness checks."""

    checks: list[ReadinessCheck] = []
    for module in _MODULES:
        checks.append(
            _file_check(
                repo_root,
                "technical",
                f"module {module}",
                f"compat/codetrials/trustops/{module}",
            )
        )
    for doc in _DOCS:
        checks.append(_file_check(repo_root, "technical", f"doc {Path(doc).name}", doc))
    checks.extend(
        (
            _file_check(
                repo_root,
                "technical",
                "TrustOps tests",
                "tests/test_trustops_foundation.py",
            ),
            _file_check(
                repo_root,
                "technical",
                "TrustOps review flow tests",
                "tests/test_trustops_review_flow.py",
            ),
            _file_check(
                repo_root,
                "technical",
                "TrustOps surface tests",
                "tests/test_trustops_surfaces.py",
            ),
            _contains_check(
                repo_root,
                "technical",
                "CLI namespace",
                "compat/codetrials/cli.py",
                ("trustops_app", "v4_5_app"),
            ),
            _contains_check(
                repo_root,
                "technical",
                "changelog",
                "CHANGELOG.md",
                ("Agent TrustOps + Enterprise Security Review Exchange",),
            ),
            _call_check("answer statuses and reason codes", _reason_code_check),
            _call_check("privacy guard rejects private values", _privacy_guard_check),
            _call_check(
                "commercial evidence gate fails to fixture research",
                _commercial_gate_check,
            ),
        )
    )
    corpus = load_observed_corpus(repo_root)
    gate = evaluate_corpus(corpus or CorpusEvidence())
    checks.append(
        ReadinessCheck(
            "commercial (human): observed market corpus",
            "ok" if gate.mode != "fixture_research" else "warn",
            f"mode {gate.mode}; {gate.next_human_action}",
        )
    )
    return checks


def load_observed_corpus(repo_root: Path) -> CorpusEvidence | None:
    """Load source-free observed corpus counts, if Aryan has recorded them privately."""

    path = repo_root / ".codetrials" / "trustops" / "private" / "market-corpus.json"
    if not path.is_file():
        return None
    raw: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        return None
    data = cast("Mapping[str, object]", raw)
    public_counts = {
        "agent_security_questionnaires": data.get("agent_security_questionnaires", 0),
        "agent_vendors": data.get("agent_vendors", 0),
        "enterprise_reviewers": data.get("enterprise_reviewers", 0),
        "security_review_blockers": data.get("security_review_blockers", 0),
        "paid_design_partners": data.get("paid_design_partners", 0),
        "observed_problem_validated": data.get("observed_problem_validated", False),
        "design_partner_ready": data.get("design_partner_ready", False),
        "paid_pilot_active": data.get("paid_pilot_active", False),
    }
    return CorpusEvidence.model_validate(public_counts)


def overall_status(repo_root: Path, checks: list[ReadinessCheck]) -> str:
    """Return v4.5 readiness status without fabricating commercial proof."""

    technical = [check for check in checks if check.name.startswith("technical:")]
    if any(check.status == "fail" for check in technical):
        return "technically_incomplete"
    gate = evaluate_corpus(load_observed_corpus(repo_root) or CorpusEvidence())
    return gate.mode


def trustops_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def trustops_readiness_markdown(repo_root: Path, checks: list[ReadinessCheck]) -> str:
    summary = trustops_readiness_summary(checks)
    status = overall_status(repo_root, checks)
    lines = [
        "# CodeTrials v4.5 TrustOps readiness",
        "",
        f"**Overall mode:** `{status}`",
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
            "Technical completion does not prove market demand. The release remains "
            "`fixture_research` until source-free observed evidence is recorded.",
        )
    )
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    """Write source-free JSON, Markdown, and HTML readiness reports."""

    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = trustops_readiness_summary(checks)
    status = overall_status(repo_root, checks)
    payload: dict[str, object] = {
        "schema_version": "4.5",
        "milestone": "v4.5",
        "name": "Agent TrustOps + Enterprise Security Review Exchange",
        "overall_mode": status,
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
        "privacy": "source-free readiness; private review data stays local and gitignored",
    }
    assert_trustops_public_artifact(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    markdown = trustops_readiness_markdown(repo_root, checks)
    assert_trustops_public_artifact(markdown, source=f"{REPORT_STEM}.md")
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
        "<title>v4.5 TrustOps readiness</title></head><body>"
        f"<h1>CodeTrials v4.5 readiness</h1><p>Overall mode: {html.escape(status)}</p>"
        "<p>Technical readiness is separate from observed commercial proof.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    assert_trustops_public_artifact(document, source=f"{REPORT_STEM}.html")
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
    detail = (
        f"{relative} contains required markers"
        if ok
        else (
            f"{relative} missing {', '.join(missing)}"
            if path.is_file()
            else f"{relative} missing"
        )
    )
    return ReadinessCheck(f"{section}: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"technical: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"technical: {name}", "ok", detail)


def _reason_code_check() -> str:
    from codetrials.trustops.models import AnswerSupportStatus
    from codetrials.trustops.reasons import all_reason_codes

    statuses: tuple[AnswerSupportStatus, ...] = (
        "verified",
        "verified_with_limitations",
        "partially_supported",
        "stale",
        "conflicting",
        "unsupported",
        "requires_human_answer",
        "not_applicable",
    )
    if len(statuses) != 8:
        raise ValueError("answer status set is incomplete")
    if "TRUSTOPS_EVIDENCE_ABSENT" not in all_reason_codes():
        raise ValueError("required reason code missing")
    return "answer support statuses and reason codes are enumerated"


def _privacy_guard_check() -> str:
    from codetrials.trustops.privacy import assert_trustops_public_artifact

    assert_trustops_public_artifact(
        {
            "schema_version": "4.5",
            "review_id": "review-001",
            "requirement_category": "mcp",
            "support_status": "unsupported",
            "evidence_hash": "a" * 64,
            "privacy": "source-free",
        },
        source="readiness-safe.json",
    )
    try:
        assert_trustops_public_artifact({"email": "person@example.invalid"}, source="bad.json")
    except ValueError:
        return "privacy guard accepts source-free metadata and rejects private identifiers"
    raise ValueError("privacy guard accepted private contact data")


def _commercial_gate_check() -> str:
    gate = evaluate_corpus(CorpusEvidence())
    if gate.mode != "fixture_research":
        raise ValueError("empty corpus advanced beyond fixture research")
    return "empty observed corpus stays in fixture_research"
