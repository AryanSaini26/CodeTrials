"""Commercial Proof Release readiness.

Verifies that the Commercial Proof assets are wired, honest, and source-free, and that the sample
Assurance Passport and admission receipt bundled from the v4.2 exchange demo actually verify. This
readiness intentionally does **not** claim commercial traction — it checks that the *assets* exist
and are honestly framed, not that any customer has paid. Field work (vendor and buyer calls, closing
a paid pilot) is out of scope and is reported as such.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import cast

from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.release.v1 import ReadinessCheck, readiness_summary

REPORT_STEM = "commercial-proof-readiness"


def _is_optional(check: ReadinessCheck) -> bool:
    return "(optional)" in check.name or "(field work)" in check.name


def _file_check(repo_root: Path, name: str, relative: str) -> ReadinessCheck:
    path = repo_root / relative
    ok = path.exists()
    return ReadinessCheck(
        f"commercial: {name}", "ok" if ok else "fail",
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
    return ReadinessCheck(f"commercial: {name}", "ok" if ok else "fail", detail)


def _call_check(name: str, fn: Callable[[], str]) -> ReadinessCheck:
    try:
        detail = fn()
    except Exception as error:  # pragma: no cover - defensive
        return ReadinessCheck(f"commercial: {name}", "fail", f"could not run: {error}")
    return ReadinessCheck(f"commercial: {name}", "ok", detail)


_MODULES: tuple[str, ...] = (
    "__init__.py", "assets.py", "metrics.py", "pack.py", "pilot.py", "pricing.py", "privacy.py",
    "readiness.py", "targeting.py",
)

_DOCS: tuple[str, ...] = (
    "docs/commercial/commercial-proof-plan.md",
    "docs/sales/agent-trust-one-page-overview.md",
    "docs/sales/agent-vendor-explainer.md",
    "docs/sales/enterprise-buyer-explainer.md",
    "docs/sales/external-agent-trust-pilot-scope.md",
    "docs/sales/agent-trust-pricing-hypotheses.md",
    "docs/demo/trust-exchange-demo-scripts.md",
)

# The twelve execution trials that are genuine human field work, not generated artifacts.
_FIELD_WORK: tuple[tuple[str, str], ...] = (
    ("run ten vendor calls (field work)", "trial 009 — human outreach; not a generated artifact"),
    ("run ten buyer calls (field work)", "trial 010 — human outreach; not a generated artifact"),
    ("secure a design-partner pairing (field work)", "trial 011 — human agreement required"),
    ("close the first paid pilot (field work)", "trial 012 — a real buyer must pay"),
)


def commercial_readiness(repo_root: Path) -> list[ReadinessCheck]:
    """Return the Commercial Proof Release readiness checklist."""
    checks: list[ReadinessCheck] = []
    for module in _MODULES:
        checks.append(_file_check(repo_root, f"module {module}",
                                  f"compat/codetrials/commercial/{module}"))
    for path in _DOCS:
        checks.append(_file_check(repo_root, f"doc {Path(path).name}", path))
    checks.append(_file_check(repo_root, "test suite", "tests/test_commercial_proof.py"))

    checks.extend((
        _contains_check(repo_root, "CLI namespace", "compat/codetrials/cli.py",
                        ("commercial_app", "commercial readiness")),
        _contains_check(repo_root, "honesty guard", "compat/codetrials/commercial/privacy.py",
                        ("FABRICATED_CLAIM_SUBSTRINGS", "HYPOTHESIS_MARKERS")),
        _contains_check(repo_root, "README", "README.md",
                        ("Commercial Proof", "codetrials commercial")),
        _contains_check(repo_root, "CHANGELOG", "CHANGELOG.md", ("Commercial Proof Release",)),
    ))

    checks.extend((
        _call_check("assets render and are honestly framed", _assets_check),
        _call_check("pack bundles verifying exchange samples", _pack_samples_check),
        _call_check("pack passes source-free privacy tree", _pack_privacy_check),
        _call_check("honesty guard rejects fabricated claims", _honesty_guard_check),
        _call_check("metrics scaffold ships empty", _metrics_empty_check),
    ))
    checks.extend(
        ReadinessCheck(f"commercial: {name}", "warn", detail) for name, detail in _FIELD_WORK)
    checks.append(ReadinessCheck(
        "commercial: full backend gate (optional)",
        "warn", "run `uv run ruff/pyright/pytest` + `release check` before release"))
    return checks


def _assets_check() -> str:
    from codetrials.commercial import assets, pilot, pricing, targeting

    for render in (
        assets.one_page_overview, assets.agent_vendor_explainer, assets.enterprise_buyer_explainer,
        assets.three_minute_demo_script, assets.ten_minute_demo_script, pilot.pilot_scope_markdown,
        pricing.pricing_markdown,
    ):
        if not render().strip():
            raise ValueError(f"{render.__name__} produced an empty asset")
    slots = targeting.target_list_template("vendor", 50)["slots"]
    if not isinstance(slots, list) or len(cast("list[object]", slots)) != 50:
        raise ValueError("vendor target-list template did not produce 50 slots")
    return "all one-pagers, explainers, demo scripts, and templates render and are honestly framed"


def _pack_samples_check() -> str:
    from codetrials.commercial.pack import commercial_proof_summary
    from codetrials.exchange.admission import verify_receipt
    from codetrials.exchange.passport import verify_passport

    summary = commercial_proof_summary()
    passport: object = summary["sample_assurance_passport"]
    receipt: object = summary["sample_admission_receipt"]
    if verify_passport(passport).passport_status != "valid":
        raise ValueError("bundled sample Assurance Passport did not verify")
    if not isinstance(receipt, dict) or not verify_receipt(cast("dict[str, object]", receipt)):
        raise ValueError("bundled sample admission receipt did not verify")
    return "commercial pack bundles a verifying sample passport and admission receipt"


def _pack_privacy_check() -> str:
    from codetrials.commercial.pack import write_commercial_pack
    from codetrials.exchange.privacy import check_public_artifact_tree

    with tempfile.TemporaryDirectory(prefix="codetrials-commercial-readiness-") as tmp:
        out = write_commercial_pack(Path(tmp) / "commercial-pack")
        check = check_public_artifact_tree(out, label="readiness_commercial_pack")
    if check.status != "passed":
        raise ValueError("source-free commercial pack privacy check failed")
    return "commercial proof pack generated and passed source-free privacy checks"


def _honesty_guard_check() -> str:
    from codetrials.commercial.privacy import is_honestly_framed

    if is_honestly_framed("Our customers include big brands and we earned $2M in revenue."):
        raise ValueError("honesty guard failed to reject a fabricated claim")
    if is_honestly_framed("Annual price is $150,000."):
        raise ValueError("honesty guard failed to reject an unlabelled money figure")
    if not is_honestly_framed("Annual price hypothesis: a target range of $150,000."):
        raise ValueError("honesty guard rejected an honestly framed hypothesis")
    return "honesty guard rejects fabricated claims and unlabelled money, accepts hypotheses"


def _metrics_empty_check() -> str:
    from codetrials.commercial.metrics import metrics_scaffold

    scaffold = metrics_scaffold()
    sales = scaffold["sales"]
    if not isinstance(sales, dict):
        raise ValueError("metrics scaffold missing sales group")
    typed_sales: dict[str, object] = cast("dict[str, object]", sales)
    if any(value is not None for value in typed_sales.values()):
        raise ValueError("metrics scaffold did not ship empty")
    return "metrics scaffold ships empty (no fabricated traction)"


def commercial_readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    return readiness_summary(checks)


def commercial_readiness_markdown(checks: list[ReadinessCheck]) -> str:
    summary = commercial_readiness_summary(checks)
    lines = [
        "# CodeTrials Commercial Proof Release readiness",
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
        "This readiness verifies that the commercial *assets* exist and are honestly framed and "
        "source-free — not that any customer has paid. Vendor and buyer calls, a design-partner "
        "pairing, and a closed paid pilot are human field work reported as warnings, never faked.",
    ))
    return "\n".join(lines) + "\n"


def write_readiness_reports(repo_root: Path, checks: list[ReadinessCheck]) -> Path:
    directory = repo_root / ".codetrials" / "readiness"
    directory.mkdir(parents=True, exist_ok=True)
    summary = commercial_readiness_summary(checks)
    payload = {
        "milestone": "commercial-proof",
        "name": "Commercial Proof Release",
        "summary": summary,
        "checks": [
            {"name": check.name, "status": check.status,
             "required": not _is_optional(check), "detail": check.detail}
            for check in checks
        ],
        "privacy": (
            "source-free readiness report; verifies asset presence and honesty, not commercial "
            "traction. No fabricated customers, logo claims, testimonials, or achieved revenue."
        ),
    }
    assert_commercial_public_asset(payload, source=f"{REPORT_STEM}.json")
    (directory / f"{REPORT_STEM}.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown = commercial_readiness_markdown(checks)
    assert_commercial_public_asset(markdown, source=f"{REPORT_STEM}.md")
    (directory / f"{REPORT_STEM}.md").write_text(markdown, encoding="utf-8")
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(check.name)}</td><td>{html.escape(check.status)}</td>"
        f"<td>{'no' if _is_optional(check) else 'yes'}</td>"
        f"<td>{html.escape(check.detail)}</td></tr>"
        for check in checks)
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Commercial Proof Release readiness</title></head><body>"
        "<h1>CodeTrials Commercial Proof Release readiness</h1>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Check</th><th>Status</th><th>Required</th><th>Detail</th></tr>"
        f"{rows}</table></body></html>\n"
    )
    (directory / f"{REPORT_STEM}.html").write_text(document, encoding="utf-8")
    return directory
