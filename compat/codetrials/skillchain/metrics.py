"""Skillchain metrics (Phase 25).

Tracks package ecosystem metrics from local records only. Demo/estimate data is clearly labeled; no
fabricated production/customer/revenue metrics.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

METRICS: tuple[str, ...] = (
    "packages_created",
    "packages_signed",
    "packages_published",
    "packages_installed",
    "packages_blocked",
    "packages_revoked",
    "active_advisories",
    "conformance_failures",
    "scan_failures",
    "sandbox_failures",
    "permission_approval_required",
    "updates_available",
    "updates_applied",
    "playbooks_packaged",
    "skills_imported",
    "skillsets_created",
)


def compute_metrics(repo_root: Path) -> dict[str, object]:
    from codetrials.skillchain.store import list_records, load_latest

    packages = list_records(repo_root, "packages")
    installs = list_records(repo_root, "installs")
    advisories = list_records(repo_root, "advisories")
    revocations = list_records(repo_root, "revocations")

    conformance = load_latest(repo_root, "conformance.json")
    scan = load_latest(repo_root, "scan-result.json")
    sandbox = load_latest(repo_root, "sandbox-validation.json")
    permissions = load_latest(repo_root, "permissions.json")
    install_plan = load_latest(repo_root, "install-plan.json")

    def _status(obj: object, key: str) -> str:
        return str(cast("dict[str, object]", obj).get(key)) if isinstance(obj, dict) else ""

    conformance_failures = 1 if _status(conformance, "status") == "package_nonconformant" else 0
    scan_failures = 1 if _status(scan, "status") == "package_scan_failed" else 0
    sandbox_failures = 1 if _status(sandbox, "status") == "package_sandbox_failed" else 0
    approval_required = 1 if (isinstance(permissions, dict)
                              and cast("dict[str, object]", permissions).get(
                                  "requires_approval")) else 0
    blocked = 1 if _status(install_plan, "decision") == "package_install_blocked" else 0

    return {
        "source": "local records (demo/estimate)",
        "packages_created": len(packages),
        "packages_installed": len(installs),
        "packages_blocked": blocked,
        "packages_revoked": len(revocations),
        "active_advisories": len(advisories),
        "conformance_failures": conformance_failures,
        "scan_failures": scan_failures,
        "sandbox_failures": sandbox_failures,
        "permission_approval_required": approval_required,
        "note": "Metrics come from local records only. No production or customer data.",
    }


def metrics_report_html(metrics: dict[str, object]) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in metrics.items()
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Skillchain metrics</title>"
        "</head><body><h1>Skillchain metrics</h1>"
        "<p><em>Local, demo/estimate data. No production metrics.</em></p>"
        f"<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>{rows}</table>"
        "</body></html>\n"
    )
