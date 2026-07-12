"""Managed local storage for the v3.4 Live GitHub + CI Pilot Bridge.

The live workspace mirrors the existing ``.codetrials/change`` layout but lives under
``.codetrials/live``. It stores source-free pilot artifacts only: configs, hashes, categories,
buckets, proofs, previews, reports, and demo/benchmark outputs.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from codetrials.live.privacy import assert_live_public_artifact

LATEST_FILES: tuple[str, ...] = (
    "live-config.yaml",
    "github-config.yaml",
    "github-app-manifest.json",
    "github-permissions.md",
    "webhook-verification.json",
    "normalized-event.json",
    "change-record.json",
    "scanner-evidence.json",
    "live-scanner-status.json",
    "assurance-run.json",
    "agentic-context.json",
    "coactive-change-risk.json",
    "change-policy-decision.json",
    "change-evidence-bundle.json",
    "change-assurance-proof.json",
    "live-check-preview.json",
    "live-check-publish.json",
    "live-pr-comment-preview.md",
    "live-pr-comment-publish.json",
    "codetrials-assurance.yml",
    "live-health.json",
    "live-pilot-report.html",
    "live-pilot-package-manifest.json",
)

RECORD_KINDS: tuple[str, ...] = (
    "github",
    "webhooks",
    "normalized-events",
    "assurance-runs",
    "checks",
    "comments",
    "ci",
    "pilots",
    "benchmarks",
    "demos",
)


def base_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "live"


def latest_dir(repo_root: Path) -> Path:
    return base_dir(repo_root) / "latest"


def init_layout(repo_root: Path) -> Path:
    base = base_dir(repo_root)
    latest = latest_dir(repo_root)
    (latest / "reports").mkdir(parents=True, exist_ok=True)
    for kind in RECORD_KINDS:
        (base / kind).mkdir(parents=True, exist_ok=True)
    return base


def is_initialized(repo_root: Path) -> bool:
    return latest_dir(repo_root).is_dir()


def save_latest(repo_root: Path, name: str, payload: object) -> Path:
    assert_live_public_artifact(payload, source=name)
    latest_dir(repo_root).mkdir(parents=True, exist_ok=True)
    path = latest_dir(repo_root) / name
    if name.endswith((".yaml", ".yml", ".md", ".html", ".jsonl")) and isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def load_latest(repo_root: Path, name: str) -> object | None:
    path = latest_dir(repo_root) / name
    if not path.is_file():
        return None
    if name.endswith((".yaml", ".yml", ".md", ".html", ".jsonl")):
        return path.read_text(encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def status_summary(repo_root: Path) -> dict[str, object]:
    summary: dict[str, object] = {"initialized": is_initialized(repo_root)}
    for name in LATEST_FILES:
        summary[name] = (latest_dir(repo_root) / name).is_file()
    for kind in RECORD_KINDS:
        directory = base_dir(repo_root) / kind
        summary[kind] = len(list(directory.iterdir())) if directory.is_dir() else 0
    return summary


def doctor(repo_root: Path) -> dict[str, object]:
    initialized = is_initialized(repo_root)
    config_present = (latest_dir(repo_root) / "live-config.yaml").is_file()
    checks = [
        {
            "name": "live workspace",
            "required": True,
            "present": initialized,
            "detail": (
                ".codetrials/live/latest exists" if initialized else "run codetrials live init"
            ),
        },
        {
            "name": "live config",
            "required": False,
            "present": config_present,
            "detail": "live-config.yaml present" if config_present else (
                "run codetrials live config init"),
        },
        {
            "name": "dry-run default",
            "required": True,
            "present": True,
            "detail": "publishing is dry-run unless future commands receive --confirm",
        },
    ]
    required_missing = sum(
        1 for check in checks if bool(check["required"]) and not bool(check["present"]))
    return {
        "schema_version": "3.4",
        "state": "live_ready" if initialized and required_missing == 0 else "live_config_invalid",
        "initialized": initialized,
        "required_missing": required_missing,
        "checks": checks,
        "label": "pilot_candidate",
        "privacy": "source-free live workspace doctor; no raw GitHub payloads or secrets",
    }


def clean(repo_root: Path, *, confirm: bool) -> list[str]:
    base = base_dir(repo_root)
    if not base.is_dir():
        return []
    targets = [p.name for p in sorted(base.iterdir())]
    if confirm:
        shutil.rmtree(base)
    return targets
