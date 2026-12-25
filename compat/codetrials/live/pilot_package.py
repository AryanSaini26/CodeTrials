"""Source-free live pilot package and report generation."""

from __future__ import annotations

import json
import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codetrials.change.common import hash_obj
from codetrials.live.checks import render_check_preview
from codetrials.live.ci import render_github_actions_workflow
from codetrials.live.comments import render_pr_comment
from codetrials.live.github_app import build_manifest, render_permissions
from codetrials.live.github_config import render_config
from codetrials.live.health import build_health_report
from codetrials.live.store import latest_dir
from codetrials.risk import scan_and_redact


def build_pilot_package(repo_root: Path, out: Path) -> dict[str, object]:
    destination = out.resolve()
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    (destination / "demo-fixtures").mkdir()

    assurance = _sample_assurance(repo_root)
    check_preview = render_check_preview(assurance)
    pr_comment = render_pr_comment(assurance)
    proof = {
        "schema_version": "3.4",
        "state": "sample_proof_ready",
        "proof_status": "valid",
        "assurance_hash": hash_obj(assurance),
        "label": "pilot_candidate",
    }
    manifest = build_manifest("observe-only")
    manifest["url"] = "source-free-placeholder"
    cast("dict[str, object]", manifest["hook_attributes"])["url"] = "source-free-placeholder"
    manifest["redirect_url"] = "source-free-placeholder"

    files: dict[str, str] = {
        "README.md": _readme(),
        "github-app-manifest.json": _json(manifest),
        "github-permissions.md": render_permissions("observe-only"),
        "github-config.example.yaml": render_config(),
        "codetrials-assurance.yml": _workflow(repo_root),
        "webhook-setup.md": _webhook_setup(),
        "privacy-boundaries.md": _privacy_boundaries(),
        "security-review.md": _security_review(),
        "demo-fixtures/source-free-event.json": _json(_sample_event()),
        "sample-assurance-run.json": _json(assurance),
        "sample-check-preview.json": _json(check_preview),
        "sample-pr-comment-preview.md": pr_comment,
        "sample-proof.json": _json(proof),
        "live-pilot-report.html": render_pilot_report(repo_root, assurance=assurance),
        "troubleshooting.md": _troubleshooting(),
    }
    for relative, text in files.items():
        _write_safe(destination / relative, text)
    manifest_payload: dict[str, object] = {
        "schema_version": "3.4",
        "state": "pilot_package_ready",
        "label": "pilot_candidate",
        "artifact_count": len(files),
        "artifacts": {
            relative: hash_obj(text)
            for relative, text in sorted(files.items())
        },
        "package_dir": str(destination),
        "reason_codes": ["LIVE_PILOT_PACKAGE_READY"],
        "privacy": "source-free package; no raw GitHub payloads, source, diffs, logs, or secrets",
    }
    _write_safe(destination / "package-manifest.json", _json(manifest_payload))
    return manifest_payload


def render_pilot_report(
    repo_root: Path,
    *,
    assurance: dict[str, object] | None = None,
) -> str:
    active_assurance = assurance or _sample_assurance(repo_root)
    health = build_health_report(repo_root)
    recommendation = active_assurance.get("recommendation", "insufficient_evidence")
    state = health.get("state", "unknown")
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>CodeTrials Live Pilot Report</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #111827; }}
    code {{ background: #f3f4f6; padding: 0.15rem 0.3rem; border-radius: 0.25rem; }}
  </style>
</head>
<body>
  <h1>CodeTrials Live Pilot Report</h1>
  <p><strong>Label:</strong> <code>pilot_candidate</code></p>
  <p><strong>Health state:</strong> <code>{state}</code></p>
  <p><strong>Sample recommendation:</strong> <code>{recommendation}</code></p>
  <h2>Included evidence</h2>
  <ul>
    <li>GitHub App manifest and permission rationale.</li>
    <li>Dry-run GitHub Actions workflow.</li>
    <li>Source-free assurance, check, comment, and proof samples.</li>
  </ul>
  <h2>Privacy boundary</h2>
  <p>This report uses hashes, categories, buckets, states, and proof status only.</p>
</body>
</html>
"""
    _assert_safe(html, "live-pilot-report.html")
    return html


def write_report(path: Path, text: str) -> None:
    _write_safe(path, text)


def _sample_assurance(repo_root: Path) -> dict[str, object]:
    latest = latest_dir(repo_root) / "assurance-run.json"
    if latest.is_file():
        payload = json.loads(latest.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            return cast("dict[str, object]", payload)
    artifacts = {
        "scanner_evidence": hash_obj({"scanner": "sample", "status": "passed"}),
        "agentic_context": hash_obj({"agent": "bot", "tool": "github"}),
        "coactive_change_risk": hash_obj({"risk": "low"}),
        "proof": hash_obj({"proof": "valid"}),
    }
    return {
        "schema_version": "3.4",
        "state": "assurance_run_ready",
        "label": "pilot_candidate",
        "recommendation": "approve_with_evidence",
        "decision_state": "passed",
        "confidence_bucket": "medium",
        "proof_valid": True,
        "artifact_hashes": artifacts,
        "artifacts": {},
        "reason_codes": ["LIVE_ASSURANCE_RUN_READY"],
        "warnings": [],
        "privacy": "source-free sample assurance artifact",
    }


def _sample_event() -> dict[str, object]:
    return {
        "schema_version": "3.4",
        "label": "pilot_candidate",
        "event_category": "pull_request",
        "action_category": "opened",
        "delivery_hash": hash_obj("delivery"),
        "repository_hash": hash_obj("repository"),
        "pr_hash": hash_obj("pull_request"),
        "sender_category": "bot",
        "agent_signal_bucket": "likely_agent",
        "reason_codes": ["LIVE_WEBHOOK_EVENT_NORMALIZED"],
    }


def _workflow(repo_root: Path) -> str:
    latest = latest_dir(repo_root) / "codetrials-assurance.yml"
    return latest.read_text(encoding="utf-8") if latest.is_file() else (
        render_github_actions_workflow("observe-only"))


def _readme() -> str:
    return """# CodeTrials Live Pilot Package

This package helps evaluate the v3.4 Live GitHub + CI Pilot Bridge with source-free artifacts.

Use the included manifest, config example, dry-run workflow, setup notes, and sample assurance
artifacts to review the pilot flow before any confirm-gated live publishing.
"""


def _webhook_setup() -> str:
    return """# Webhook setup

1. Create the GitHub App from `github-app-manifest.json`.
2. Keep secret values in environment variables only.
3. Verify captured events with `codetrials live webhook verify`.
4. Normalize events before assurance; do not store raw event bodies in CodeTrials artifacts.
"""


def _privacy_boundaries() -> str:
    return """# Privacy boundaries

The live bridge stores hashes, categories, buckets, reason codes, recommendations, previews, and
proof status. It does not store source, raw diffs, raw event bodies, prompts, logs, identities,
URLs, or secret values.
"""


def _security_review() -> str:
    return """# Security review

- Publishing is dry-run by default.
- Live check or comment publishing requires separate confirm-gated commands.
- GitHub permissions are least-privilege for the selected mode.
- Tests and package samples use deterministic source-free data.
"""


def _troubleshooting() -> str:
    return """# Troubleshooting

- Run `codetrials live doctor --all` to check the local setup.
- Run `codetrials live ci github-actions validate codetrials-assurance.yml` before copying it.
- If assurance is insufficient, add source-free scanner status with `codetrials live scanner`.
"""


def _json(payload: Mapping[str, object]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _write_safe(path: Path, text: str) -> None:
    _assert_safe(text, str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _assert_safe(text: str, source: str) -> None:
    redacted = scan_and_redact(text, source)
    if redacted.matches:
        raise ValueError(f"{source}: contains secret-like values")
    lowered = text.lower()
    forbidden = (
        "codetrials-live-fixture-secret",
        "raw_diff",
        "source_code",
        "github_pat_",
        "ghp_",
        "sk-ant-",
        "api_key=",
        "token=",
        "password=",
    )
    found = [item for item in forbidden if item in lowered]
    if found:
        raise ValueError(f"{source}: contains unsafe content: {', '.join(found)}")
