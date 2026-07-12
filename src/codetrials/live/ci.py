"""GitHub Actions workflow templates for the v3.4 live pilot bridge."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, cast

import yaml

from codetrials.risk import scan_and_redact

WorkflowMode = Literal["observe-only", "comment-only", "check-required", "strict-gate"]

WORKFLOW_MODES: tuple[WorkflowMode, ...] = (
    "observe-only",
    "comment-only",
    "check-required",
    "strict-gate",
)

_MODE_SUMMARIES: dict[WorkflowMode, str] = {
    "observe-only": "run assurance and upload source-free artifacts without PR publishing",
    "comment-only": "render and dry-run a PR comment preview",
    "check-required": "render and dry-run a GitHub check preview",
    "strict-gate": "render previews and fail CI unless the recommendation approves with evidence",
}


def render_github_actions_workflow(mode: WorkflowMode = "observe-only") -> str:
    _require_mode(mode)
    steps = [
        "      - uses: actions/checkout@v4",
        "      - uses: astral-sh/setup-uv@v6",
        "        with:",
        '          python-version: "3.12"',
        "          enable-cache: true",
        "      - name: Install locked environment",
        "        run: uv sync --frozen --all-groups",
        "      - name: Initialize live workspace",
        "        run: uv run codetrials live init --out .codetrials/live/latest",
        "      - name: Normalize GitHub event fixture",
        "        run: >-",
        "          uv run codetrials live webhook replay-fixture",
        "          --from fixtures/live/github/pull-request-opened.json",
        "          --out .codetrials/live/latest/normalized-event.json",
        "      - name: Run live assurance",
        "        id: assurance",
        "        continue-on-error: true",
        "        run: >-",
        "          uv run codetrials live assurance run",
        "          --event .codetrials/live/latest/normalized-event.json",
        "          --out .codetrials/live/latest/assurance-run.json",
        "      - name: Preview GitHub check",
        "        if: always()",
        "        run: >-",
        "          uv run codetrials live checks preview",
        "          --from .codetrials/live/latest/assurance-run.json",
        "          --out .codetrials/live/latest/live-check-preview.json",
        "      - name: Preview PR comment",
        "        if: always()",
        "        run: >-",
        "          uv run codetrials live pr-comment preview",
        "          --from .codetrials/live/latest/assurance-run.json",
        "          --out .codetrials/live/latest/live-pr-comment-preview.md",
    ]
    if mode in {"check-required", "strict-gate"}:
        steps.extend([
            "      - name: Dry-run GitHub check publish",
            "        if: always()",
            "        run: >-",
            "          uv run codetrials live checks publish",
            "          --from .codetrials/live/latest/assurance-run.json",
            "          --dry-run",
            "          --out .codetrials/live/latest/live-check-publish.json",
        ])
    if mode in {"comment-only", "strict-gate"}:
        steps.extend([
            "      - name: Dry-run PR comment publish",
            "        if: always()",
            "        run: >-",
            "          uv run codetrials live pr-comment publish",
            "          --from .codetrials/live/latest/assurance-run.json",
            "          --dry-run",
            "          --out .codetrials/live/latest/live-pr-comment-publish.json",
        ])
    steps.extend([
        "      - name: Upload CodeTrials live artifacts",
        "        uses: actions/upload-artifact@v4",
        "        if: always()",
        "        with:",
        "          name: codetrials-live-assurance",
        "          path: .codetrials/live/latest",
        "          if-no-files-found: warn",
    ])
    if mode == "strict-gate":
        steps.extend([
            "      - name: Enforce CodeTrials strict gate",
            "        if: always()",
            "        run: >-",
            "          uv run python -m codetrials.live.ci",
            "          .codetrials/live/latest/assurance-run.json",
        ])

    workflow = "\n".join([
        "name: CodeTrials Live Assurance",
        "",
        '"on":',
        "  pull_request:",
        "  workflow_dispatch:",
        "",
        "permissions:",
        "  contents: read",
        *(_mode_permissions(mode)),
        "",
        "jobs:",
        "  codetrials-live:",
        "    runs-on: ubuntu-latest",
        "    env:",
        f"      CODETRIALS_LIVE_MODE: {mode}",
        "      CODETRIALS_LIVE_PUBLISH: dry_run",
        "    steps:",
        *steps,
        "",
    ])
    _assert_workflow_safe(workflow)
    return workflow


def validate_github_actions_workflow(text: str) -> dict[str, object]:
    _assert_workflow_safe(text)
    try:
        payload = yaml.load(text, Loader=yaml.BaseLoader)
    except yaml.YAMLError as error:
        raise ValueError(f"invalid GitHub Actions YAML: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError("GitHub Actions workflow must be a YAML mapping")
    workflow = cast("dict[str, object]", payload)
    required = ("name", "on", "permissions", "jobs")
    missing = [key for key in required if key not in workflow]
    if missing:
        raise ValueError(f"GitHub Actions workflow missing required keys: {', '.join(missing)}")
    jobs = workflow.get("jobs")
    if not isinstance(jobs, dict) or "codetrials-live" not in jobs:
        raise ValueError("GitHub Actions workflow must define jobs.codetrials-live")
    text_lower = text.lower()
    required_commands = (
        "codetrials live init",
        "codetrials live assurance run",
        "codetrials live checks preview",
        "codetrials live pr-comment preview",
        "actions/upload-artifact@v4",
    )
    missing_commands = [command for command in required_commands if command not in text_lower]
    if missing_commands:
        raise ValueError(f"workflow missing commands: {', '.join(missing_commands)}")
    mode = _mode_from_text(text)
    return {
        "schema_version": "3.4",
        "state": "ci_template_ready",
        "mode": mode,
        "job": "codetrials-live",
        "dry_run_default": "--dry-run" in text or mode == "observe-only",
        "live_publish_confirmed": "--confirm" in text,
        "reason_codes": ["LIVE_CI_TEMPLATE_READY"],
        "label": "pilot_candidate",
    }


def explain_github_actions_workflow(text: str) -> str:
    validation = validate_github_actions_workflow(text)
    mode = cast("WorkflowMode", validation["mode"])
    lines = [
        "# CodeTrials live GitHub Actions workflow",
        "",
        f"- Mode: `{mode}` — {_MODE_SUMMARIES[mode]}.",
        "- Permissions stay least-privilege for the selected mode.",
        "- The template generates source-free normalized event, assurance, check, and comment "
        "artifacts.",
        "- Publishing steps are dry-run only; live publishing requires a separate confirm-gated "
        "command.",
        "- Artifacts are uploaded from `.codetrials/live/latest` for pilot review.",
    ]
    if mode == "strict-gate":
        lines.append("- Strict gate fails CI unless assurance recommends `approve_with_evidence`.")
    return "\n".join(lines) + "\n"


def write_workflow(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def strict_gate(path: Path) -> int:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 1
    if not isinstance(payload, dict):
        return 1
    run = cast("dict[str, object]", payload)
    return 0 if run.get("recommendation") == "approve_with_evidence" else 1


def _mode_permissions(mode: WorkflowMode) -> list[str]:
    if mode == "observe-only":
        return []
    if mode == "comment-only":
        return ["  pull-requests: write"]
    if mode == "check-required":
        return ["  checks: write"]
    return ["  pull-requests: write", "  checks: write"]


def _mode_from_text(text: str) -> WorkflowMode:
    for mode in WORKFLOW_MODES:
        if f"CODETRIALS_LIVE_MODE: {mode}" in text:
            return mode
    raise ValueError("workflow missing supported CODETRIALS_LIVE_MODE")


def _require_mode(mode: str) -> WorkflowMode:
    if mode not in WORKFLOW_MODES:
        choices = ", ".join(WORKFLOW_MODES)
        raise ValueError(f"unknown live CI mode: {mode}. Choose one of: {choices}")
    return mode


def _assert_workflow_safe(text: str) -> None:
    redacted = scan_and_redact(text, "codetrials-assurance.yml")
    if redacted.matches:
        raise ValueError("workflow contains secret-like values")
    lowered = text.lower()
    forbidden_substrings = (
        "raw_diff",
        "source_code",
        "private_key",
        "ghp_",
        "sk-ant-",
        "api_key=",
        "token=",
        "password=",
        "--confirm",
        "--no-dry-run",
        "gh api ",
        "curl ",
    )
    found = [value for value in forbidden_substrings if value in lowered]
    if found:
        raise ValueError(f"workflow contains unsafe live/private content: {', '.join(found)}")


if __name__ == "__main__":
    import sys

    raise SystemExit(strict_gate(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("")))
