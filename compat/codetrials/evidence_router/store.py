"""Local persistence for the Evidence Router (``.codetrials/evidence-router``).

Latest-pointer artifacts live under ``latest/``; keyed records live under record-kind directories.
Mirrors the Control Tower/Exposure/Identity stores exactly. Public-safe projections only; no source,
diffs, prompts, logs, traces, tool inputs/outputs, paths, repo/branch/org names, URLs, emails,
usernames, secrets, tokens, private keys, webhook URLs, or destination identifiers.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import cast

LATEST_FILES: tuple[str, ...] = (
    "evidence-router-config.yaml",
    "finding.json",
    "normalized-finding.json",
    "routing-evidence.json",
    "profile-validation.json",
    "routing-decision.json",
    "ocsf-event.json",
    "ecs-event.json",
    "slack-alert-preview.json",
    "jira-ticket-preview.json",
    "linear-ticket-preview.json",
    "github-issue-preview.json",
    "github-check-preview.json",
    "github-pr-comment-preview.md",
    "pagerduty-event-preview.json",
    "splunk-hec-preview.json",
    "elastic-event-preview.json",
    "datadog-event-preview.json",
    "webhook-preview.json",
    "export-proof.json",
    "evidence-router-bundle.json",
    "evidence-router-report.html",
    "evidence-router-report.md",
    "integration-health.json",
)

RECORD_KINDS: tuple[str, ...] = (
    "findings",
    "evidence",
    "profiles",
    "decisions",
    "normalized",
    "previews",
    "exports",
    "proofs",
    "reports",
    "health",
    "demos",
    "benchmarks",
)


def base_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "evidence-router"


def latest_dir(repo_root: Path) -> Path:
    return base_dir(repo_root) / "latest"


def init_layout(repo_root: Path) -> Path:
    base = base_dir(repo_root)
    (base / "latest").mkdir(parents=True, exist_ok=True)
    (base / "latest" / "reports").mkdir(parents=True, exist_ok=True)
    (base / "reports").mkdir(parents=True, exist_ok=True)
    for kind in RECORD_KINDS:
        (base / kind).mkdir(parents=True, exist_ok=True)
    return base


def is_initialized(repo_root: Path) -> bool:
    return latest_dir(repo_root).is_dir()


def save_latest(repo_root: Path, name: str, payload: object) -> Path:
    latest_dir(repo_root).mkdir(parents=True, exist_ok=True)
    path = latest_dir(repo_root) / name
    if name.endswith((".yaml", ".yml", ".jsonl", ".md", ".html", ".dot")) and isinstance(
        payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_latest(repo_root: Path, name: str) -> object | None:
    path = latest_dir(repo_root) / name
    if not path.is_file():
        return None
    if name.endswith((".yaml", ".yml", ".jsonl", ".md", ".html", ".dot")):
        return path.read_text(encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def _kind_dir(repo_root: Path, kind: str) -> Path:
    path = base_dir(repo_root) / kind
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_record(repo_root: Path, kind: str, key: str, payload: object) -> Path:
    path = _kind_dir(repo_root, kind) / f"{key}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (_kind_dir(repo_root, kind) / "latest.json").write_text(
        json.dumps({"key": key}) + "\n", encoding="utf-8")
    return path


def load_record(repo_root: Path, kind: str, key: str) -> object | None:
    if key == "latest":
        resolved = latest_key(repo_root, kind)
        if resolved is None:
            return None
        key = resolved
    path = _kind_dir(repo_root, kind) / f"{key}.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def latest_key(repo_root: Path, kind: str) -> str | None:
    path = base_dir(repo_root) / kind / "latest.json"
    if not path.is_file():
        return None
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    key = raw.get("key")
    return str(key) if key else None


def status_summary(repo_root: Path) -> dict[str, object]:
    summary: dict[str, object] = {"initialized": is_initialized(repo_root)}
    for name in LATEST_FILES:
        summary[name] = (latest_dir(repo_root) / name).is_file()
    for kind in RECORD_KINDS:
        directory = base_dir(repo_root) / kind
        summary[kind] = (
            len([p for p in directory.glob("*.json") if p.name != "latest.json"])
            if directory.is_dir() else 0)
    return summary


def clean(repo_root: Path, *, confirm: bool) -> list[str]:
    base = base_dir(repo_root)
    if not base.is_dir():
        return []
    targets = [p.name for p in sorted(base.iterdir())]
    if confirm:
        shutil.rmtree(base)
    return targets


def repo_ref_hash(repo_root: Path) -> str:
    return hashlib.sha256(str(repo_root.resolve()).encode("utf-8")).hexdigest()


_DOCTOR_ARTIFACTS: tuple[tuple[str, str, bool], ...] = (
    ("normalized finding", "normalized-finding.json", True),
    ("routing evidence", "routing-evidence.json", False),
    ("routing decision", "routing-decision.json", False),
    ("ocsf event", "ocsf-event.json", False),
    ("ecs event", "ecs-event.json", False),
    ("export proof", "export-proof.json", False),
    ("evidence router bundle", "evidence-router-bundle.json", False),
    ("integration health", "integration-health.json", False),
)


def doctor(repo_root: Path) -> dict[str, object]:
    """Diagnose an Evidence Router workspace: which artifacts exist and whether it is ready."""
    initialized = is_initialized(repo_root)
    checks: list[dict[str, object]] = []
    required_missing = 0
    for name, artifact, required in _DOCTOR_ARTIFACTS:
        present = (latest_dir(repo_root) / artifact).is_file()
        if required and not present:
            required_missing += 1
        checks.append({
            "name": name, "artifact": artifact, "required": required, "present": present,
        })
    state = "route_ready" if initialized and not required_missing else (
        "route_insufficient_evidence")
    return {
        "initialized": initialized,
        "state": state,
        "required_missing": required_missing,
        "checks": checks,
    }
