"""Launch Kit local storage helpers.

The v3.0 Launch Kit stores source-free design-partner and assessment workflow artifacts under
``.codetrials/launch``. It intentionally does not store customer names, repo names, URLs, prompts,
logs, diffs, source code, secrets, or private buyer data.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

LAUNCH_LAYOUT_DIRS: tuple[str, ...] = (
    "latest",
    "intakes",
    "scopes",
    "assessments",
    "proposals",
    "outreach",
    "pilots",
    "case-studies",
    "demos",
)

LAUNCH_LATEST_FILES: tuple[str, ...] = (
    "launch-config.yaml",
    "intake.json",
    "qualification-score.json",
    "pilot-scope.md",
    "mutual-action-plan.md",
    "success-criteria.json",
    "assessment-manifest.json",
    "executive-summary.md",
    "proposal.md",
    "paid-assessment-proposal.md",
    "pilot-summary.md",
    "case-study-draft.md",
    "launch-report.html",
)

LAUNCH_LATEST_DIRS: tuple[str, ...] = (
    "launch-security-review-package",
    "outreach",
    "reports",
)


def launch_base(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "launch"


def launch_latest(repo_root: Path) -> Path:
    return launch_base(repo_root) / "latest"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json(payload: dict[str, object]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def default_config() -> str:
    return """\
# CodeTrials Launch Kit config
version: "1.0"
offer: ai_coding_agent_security_assessment
default_profile: github-mcp-ci
artifact_label: local_demo
privacy_profile: source_free
pricing:
  feedback_call: free
  design_partner: free_to_2k
  early_paid_assessment: 2k_to_5k
  serious_paid_pilot: 5k_to_15k
personas:
  - appsec
  - platform-lead
  - security-lead
"""


def _placeholder(name: str) -> str:
    if name == "launch-config.yaml":
        return default_config()
    if name.endswith(".json"):
        return _json({
            "schema_version": "3.0",
            "artifact": name,
            "state": "pending",
            "label": "local_demo",
            "updated_at": _now(),
            "privacy": (
                "source-free placeholder; no source, prompts, logs, diffs, repo names, URLs, "
                "customer data, secrets, or private buyer data"
            ),
        })
    if name.endswith(".md"):
        title = name.removesuffix(".md").replace("-", " ").title()
        return (
            f"# {title}\n\n"
            "Status: pending.\n\n"
            "Label: local_demo.\n\n"
            "Privacy: source-free placeholder; no customer names, repo names, URLs, source code, "
            "prompts, raw logs, diffs, or secrets.\n"
        )
    if name.endswith(".html"):
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>CodeTrials Launch Kit</title></head><body>"
            "<h1>CodeTrials Launch Kit</h1>"
            "<p>Status: pending. Label: local_demo. Source-free local artifact.</p>"
            "</body></html>\n"
        )
    raise ValueError(f"unsupported launch placeholder: {name}")


def init_launch_layout(repo_root: Path, out: Path | None = None) -> Path:
    """Create the managed Launch Kit layout and return the latest directory."""
    target = out if out is not None else launch_latest(repo_root)
    if target.name == "latest":
        base = target.parent
        latest = target
    else:
        base = target
        latest = target / "latest"
    for directory in LAUNCH_LAYOUT_DIRS:
        (base / directory).mkdir(parents=True, exist_ok=True)
    for directory in LAUNCH_LATEST_DIRS:
        (latest / directory).mkdir(parents=True, exist_ok=True)
    for name in LAUNCH_LATEST_FILES:
        path = latest / name
        if not path.exists():
            path.write_text(_placeholder(name), encoding="utf-8")
    (latest / "outreach" / "README.md").write_text(
        "# Launch outreach\n\nSource-free editable outreach drafts will be written here.\n",
        encoding="utf-8",
    )
    (latest / "launch-security-review-package" / "README.md").write_text(
        "# Launch security review package\n\nPending generated package. Local_demo only.\n",
        encoding="utf-8",
    )
    return latest


def is_initialized(repo_root: Path) -> bool:
    latest = launch_latest(repo_root)
    return latest.is_dir() and (latest / "launch-config.yaml").is_file()


def _present(path: Path) -> str:
    return "yes" if path.exists() else "no"


def status_summary(repo_root: Path) -> dict[str, object]:
    base = launch_base(repo_root)
    latest = launch_latest(repo_root)
    return {
        "initialized": is_initialized(repo_root),
        "base": str(base),
        "latest": str(latest),
        "launch_config": _present(latest / "launch-config.yaml"),
        "intake": _present(latest / "intake.json"),
        "qualification_score": _present(latest / "qualification-score.json"),
        "pilot_scope": _present(latest / "pilot-scope.md"),
        "mutual_action_plan": _present(latest / "mutual-action-plan.md"),
        "success_criteria": _present(latest / "success-criteria.json"),
        "assessment_manifest": _present(latest / "assessment-manifest.json"),
        "executive_summary": _present(latest / "executive-summary.md"),
        "security_review_package": _present(latest / "launch-security-review-package"),
        "proposal": _present(latest / "proposal.md"),
        "paid_assessment_proposal": _present(latest / "paid-assessment-proposal.md"),
        "outreach": _present(latest / "outreach"),
        "pilot_summary": _present(latest / "pilot-summary.md"),
        "case_study_draft": _present(latest / "case-study-draft.md"),
        "launch_report": _present(latest / "launch-report.html"),
        "reports": _present(latest / "reports"),
    }


@dataclass(frozen=True, slots=True)
class DoctorCheck:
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
    latest = launch_latest(repo_root)
    checks = [
        DoctorCheck("launch layout", True, latest.is_dir(), str(latest)),
        DoctorCheck(
            "launch config",
            True,
            (latest / "launch-config.yaml").is_file(),
            "local source-free launch configuration",
        ),
        DoctorCheck(
            "buyer intake placeholder",
            True,
            (latest / "intake.json").is_file(),
            "source-free intake artifact",
        ),
        DoctorCheck(
            "assessment manifest placeholder",
            True,
            (latest / "assessment-manifest.json").is_file(),
            "assessment package manifest",
        ),
        DoctorCheck(
            "proposal placeholder",
            False,
            (latest / "proposal.md").is_file(),
            "editable design-partner proposal",
        ),
        DoctorCheck(
            "outreach directory",
            False,
            (latest / "outreach").is_dir(),
            "editable outreach drafts",
        ),
        DoctorCheck(
            "security review package directory",
            False,
            (latest / "launch-security-review-package").is_dir(),
            "source-free security review package",
        ),
    ]
    blocking = [check.name for check in checks if check.required and not check.present]
    state = "launch_ready" if not blocking else "launch_config_invalid"
    return {
        "schema_version": "3.0",
        "state": state,
        "blocking": blocking,
        "checks": [check.to_dict() for check in checks],
        "public_safe_summary": (
            f"launch doctor {state}: {len(blocking)} blocking issue(s)"
        ),
    }


def _managed_target(repo_root: Path) -> Path:
    target = launch_base(repo_root)
    resolved = target.resolve()
    root = repo_root.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ValueError(f"refusing to clean launch path outside repository: {target}") from error
    if target.name != "launch" or target.parent.name != ".codetrials":
        raise ValueError(f"refusing to clean unmanaged launch path: {target}")
    return target


def clean(repo_root: Path, *, confirm: bool = False) -> list[str]:
    """Return managed cleanup targets; delete only when ``confirm`` is true."""
    target = _managed_target(repo_root)
    if not target.exists():
        return []
    targets = [str(target)]
    if confirm:
        shutil.rmtree(target)
    return targets
