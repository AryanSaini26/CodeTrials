"""Public Launch Surface local storage helpers.

The v3.1 market layer stores source-free public launch and founder-led-sales artifacts under
``.codetrials/market``. It intentionally keeps public artifacts free of names, emails, real URLs,
repo identifiers, source code, prompts, raw logs, diffs, secrets, customer claims, revenue claims,
and production adoption claims.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

MARKET_LAYOUT_DIRS: tuple[str, ...] = (
    "latest",
    "positioning",
    "site",
    "demo",
    "reports-gallery",
    "pipeline",
    "sales-calls",
    "launches",
    "demos",
)

MARKET_LATEST_FILES: tuple[str, ...] = (
    "market-config.yaml",
    "positioning.json",
    "landing-page.md",
    "landing-page.html",
    "demo-request-schema.json",
    "pipeline.json",
    "discovery-call-plan.md",
    "call-notes-template.md",
    "pilot-conversion-plan.md",
    "public-launch-checklist.md",
    "public-asset-validation.json",
    "market-report.html",
)

MARKET_LATEST_DIRS: tuple[str, ...] = ("reports",)


def market_base(repo_root: Path) -> Path:
    """Return the managed market workspace base directory."""

    return repo_root / ".codetrials" / "market"


def market_latest(repo_root: Path) -> Path:
    """Return the managed latest market workspace directory."""

    return market_base(repo_root) / "latest"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json(payload: dict[str, object]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _default_config() -> str:
    return "\n".join(
        (
            'version: "1.0"',
            "offer: ai_coding_agent_security_assessment",
            "primary_cta: request_demo",
            "artifact_label: sample",
            "privacy_profile: source_free",
            "target_personas:",
            "  - appsec",
            "  - platform_lead",
            "  - developer_productivity",
            "  - ai_governance",
            "  - startup_cto",
            "site:",
            "  generate_html: true",
            "  generate_markdown: true",
            "  include_sample_reports: true",
            "  include_demo_request_form: true",
            "pipeline:",
            "  stages:",
            "    - target",
            "    - contacted",
            "    - discovery",
            "    - demo",
            "    - pilot_scoped",
            "    - proposal_sent",
            "    - pilot_active",
            "    - closed_won",
            "    - closed_lost",
            "",
        )
    )


def _placeholder(name: str) -> str:
    if name == "market-config.yaml":
        return _default_config()
    if name == "pipeline.json":
        return _json(
            {
                "schema_version": "1.0",
                "artifact": name,
                "state": "pipeline_ready",
                "label": "sample",
                "stages": [
                    "target",
                    "contacted",
                    "discovery",
                    "demo",
                    "pilot_scoped",
                    "proposal_sent",
                    "pilot_active",
                    "closed_won",
                    "closed_lost",
                ],
                "leads": [],
                "updated_at": _now(),
                "privacy": "source-free placeholder; no names, emails, URLs, or private notes",
            }
        )
    if name.endswith(".json"):
        return _json(
            {
                "schema_version": "1.0",
                "artifact": name,
                "state": "pending",
                "label": "sample",
                "updated_at": _now(),
                "privacy": (
                    "source-free placeholder; no source, prompts, raw logs, diffs, repo names, "
                    "URLs, emails, names, secrets, fake customers, revenue, or production claims"
                ),
            }
        )
    if name.endswith(".md"):
        title = name.removesuffix(".md").replace("-", " ").title()
        return (
            f"# {title}\n\n"
            "Status: pending.\n\n"
            "Label: sample.\n\n"
            "Privacy: source-free placeholder; no source code, prompts, raw logs, diffs, repo "
            "names, URLs, emails, names, secrets, fake customer claims, revenue claims, or "
            "production adoption claims.\n"
        )
    if name.endswith(".html"):
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>CodeTrials Public Launch Surface</title></head><body>"
            "<h1>CodeTrials Public Launch Surface</h1>"
            "<p>Status: pending. Label: sample. Source-free local artifact.</p>"
            "</body></html>\n"
        )
    raise ValueError(f"unsupported market placeholder: {name}")


def init_market_layout(repo_root: Path, out: Path | None = None) -> Path:
    """Create the managed market layout and return the latest directory."""

    target = out if out is not None else market_latest(repo_root)
    if target.name == "latest":
        base = target.parent
        latest = target
    else:
        base = target
        latest = target / "latest"
    for directory in MARKET_LAYOUT_DIRS:
        (base / directory).mkdir(parents=True, exist_ok=True)
    for directory in MARKET_LATEST_DIRS:
        (latest / directory).mkdir(parents=True, exist_ok=True)
    for name in MARKET_LATEST_FILES:
        path = latest / name
        if not path.exists():
            path.write_text(_placeholder(name), encoding="utf-8")
    (latest / "reports" / "README.md").write_text(
        "# Market report gallery\n\nSource-free sample reports will be written here.\n",
        encoding="utf-8",
    )
    return latest


def is_initialized(repo_root: Path) -> bool:
    """Return whether the managed market latest directory exists."""

    latest = market_latest(repo_root)
    return latest.is_dir() and (latest / "market-config.yaml").is_file()


def _present(path: Path) -> str:
    return "yes" if path.exists() else "no"


def status_summary(repo_root: Path) -> dict[str, object]:
    """Return a source-free market workspace status summary."""

    base = market_base(repo_root)
    latest = market_latest(repo_root)
    return {
        "initialized": is_initialized(repo_root),
        "base": str(base),
        "latest": str(latest),
        "market_config": _present(latest / "market-config.yaml"),
        "positioning": _present(latest / "positioning.json"),
        "landing_page_markdown": _present(latest / "landing-page.md"),
        "landing_page_html": _present(latest / "landing-page.html"),
        "demo_request_schema": _present(latest / "demo-request-schema.json"),
        "pipeline": _present(latest / "pipeline.json"),
        "discovery_call_plan": _present(latest / "discovery-call-plan.md"),
        "call_notes_template": _present(latest / "call-notes-template.md"),
        "pilot_conversion_plan": _present(latest / "pilot-conversion-plan.md"),
        "public_launch_checklist": _present(latest / "public-launch-checklist.md"),
        "public_asset_validation": _present(latest / "public-asset-validation.json"),
        "market_report": _present(latest / "market-report.html"),
        "reports": _present(latest / "reports"),
    }


@dataclass(frozen=True, slots=True)
class DoctorCheck:
    """One market workspace doctor check."""

    name: str
    required: bool
    present: bool
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "required": self.required,
            "present": self.present,
            "detail": self.detail,
        }


def doctor(repo_root: Path) -> dict[str, object]:
    """Diagnose Public Launch Surface readiness."""

    latest = market_latest(repo_root)
    checks = [
        DoctorCheck("market layout", True, latest.is_dir(), str(latest)),
        DoctorCheck(
            "market config",
            True,
            (latest / "market-config.yaml").is_file(),
            "source-free public launch configuration",
        ),
        DoctorCheck(
            "positioning placeholder",
            True,
            (latest / "positioning.json").is_file(),
            "public positioning artifact",
        ),
        DoctorCheck(
            "demo request schema placeholder",
            True,
            (latest / "demo-request-schema.json").is_file(),
            "demo request schema artifact",
        ),
        DoctorCheck(
            "pipeline placeholder",
            True,
            (latest / "pipeline.json").is_file(),
            "founder-led sales pipeline artifact",
        ),
        DoctorCheck(
            "reports directory",
            False,
            (latest / "reports").is_dir(),
            "sample report gallery output",
        ),
        DoctorCheck(
            "market report placeholder",
            False,
            (latest / "market-report.html").is_file(),
            "source-free public launch report",
        ),
    ]
    blocking = [check.name for check in checks if check.required and not check.present]
    state = "market_ready" if not blocking else "market_config_invalid"
    return {
        "schema_version": "1.0",
        "state": state,
        "blocking": blocking,
        "checks": [check.to_dict() for check in checks],
        "public_safe_summary": f"market doctor {state}: {len(blocking)} blocking issue(s)",
    }


def _managed_target(repo_root: Path) -> Path:
    target = market_base(repo_root)
    resolved = target.resolve()
    root = repo_root.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ValueError(f"refusing to manage market path outside repository: {target}") from error
    if resolved == root:
        raise ValueError("refusing to clean repository root")
    return target


def clean(repo_root: Path, *, confirm: bool = False) -> list[str]:
    """Remove managed market storage only when confirm is true."""

    target = _managed_target(repo_root)
    if not target.exists():
        return []
    if not target.is_dir():
        raise ValueError(f"managed market path is not a directory: {target}")
    targets = [str(target)]
    if confirm:
        shutil.rmtree(target)
    return targets

