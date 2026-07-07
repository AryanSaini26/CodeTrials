"""Production Pilot Runtime storage and health helpers (v2.7).

This module manages ``.codetrials/pilot/`` for the live-shaped pilot runtime. It intentionally
does not replace the older sales-pilot workspace under ``.codetrials/pilots/<id>/``.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PILOT_LAYOUT_DIRS: tuple[str, ...] = (
    "latest",
    "integrations",
    "telemetry",
    "privacy",
    "refresh",
    "proofs",
    "demo-fixtures",
)

PILOT_LATEST_FILES: tuple[str, ...] = (
    "pilot-config.yaml",
    "integration-state.json",
    "github-app-manifest.json",
    "webhook-state.json",
    "github-webhook-events.json",
    "mcp-sensor-config.json",
    "mcp-events.json",
    "ci-events.json",
    "telemetry-schema.json",
    "privacy-policy.yaml",
    "normalized-telemetry.json",
    "refresh-plan.json",
    "refresh-result.json",
    "pilot-report.html",
    "pilot-proof.json",
)


def pilot_base(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "pilot"


def pilot_latest(repo_root: Path) -> Path:
    return pilot_base(repo_root) / "latest"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json(payload: dict[str, object]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def default_config() -> str:
    return """\
version: "2.7"
name: production-pilot-runtime
mode: observe
privacy_profile: source-free
confirm_required:
  quarantine: true
  kill_session: true
  write_actions: true
integrations:
  github_app: observe-only
  webhook_receiver: fixture
  mcp_sensor: observe
  ci_connector: fixture
storage:
  raw_source: forbidden
  raw_diffs: forbidden
  raw_prompts: forbidden
  raw_logs: forbidden
  secrets: forbidden
"""


def default_privacy_policy() -> str:
    return """\
version: "2.7"
profile: source-free
forbidden_fields:
  - source_code
  - raw_diff
  - raw_prompt
  - raw_log
  - secret
  - private_repo_name
  - private_path
  - customer_identifier
  - production_telemetry
  - developer_identifier
allowed_fields:
  - event_id
  - source
  - occurred_at
  - agent_bucket
  - tool_bucket
  - permission_bucket
  - data_label_bucket
  - decision_bucket
  - risk_bucket
  - artifact_hash
"""


def _placeholder(name: str) -> str:
    if name.endswith(".json"):
        return _json({
            "schema_version": "2.7",
            "artifact": name,
            "state": "pending",
            "demo_mode": True,
            "updated_at": _now(),
            "privacy": "source-free; no source, secrets, prompts, raw logs, or raw diffs",
        })
    if name.endswith(".html"):
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>CodeTrials pilot runtime</title></head><body>"
            "<h1>CodeTrials Production Pilot Runtime</h1>"
            "<p>Pending first refresh. Source-free local artifact.</p>"
            "</body></html>\n"
        )
    raise ValueError(f"unsupported placeholder: {name}")


def init_runtime_layout(repo_root: Path, out: Path | None = None) -> Path:
    """Create the managed Production Pilot Runtime layout."""
    target = out if out is not None else pilot_latest(repo_root)
    base = target.parent if target.name == "latest" else target
    if target.name == "latest":
        root = base
        latest = target
    else:
        root = target
        latest = target / "latest"
    for directory in PILOT_LAYOUT_DIRS:
        (root / directory).mkdir(parents=True, exist_ok=True)
    (latest / "reports").mkdir(parents=True, exist_ok=True)
    (latest / "pilot-config.yaml").write_text(default_config(), encoding="utf-8")
    (latest / "privacy-policy.yaml").write_text(default_privacy_policy(), encoding="utf-8")
    for name in PILOT_LATEST_FILES:
        path = latest / name
        if path.exists() or name in {"pilot-config.yaml", "privacy-policy.yaml"}:
            continue
        path.write_text(_placeholder(name), encoding="utf-8")
    return latest


def is_initialized(repo_root: Path) -> bool:
    latest = pilot_latest(repo_root)
    return latest.is_dir() and (latest / "pilot-config.yaml").is_file()


def _present(path: Path) -> str:
    return "yes" if path.exists() else "no"


def status_summary(repo_root: Path) -> dict[str, object]:
    latest = pilot_latest(repo_root)
    base = pilot_base(repo_root)
    return {
        "initialized": is_initialized(repo_root),
        "base": str(base),
        "latest": str(latest),
        "pilot_config": _present(latest / "pilot-config.yaml"),
        "integration_state": _present(latest / "integration-state.json"),
        "github_app_manifest": _present(latest / "github-app-manifest.json"),
        "webhook_state": _present(latest / "webhook-state.json"),
        "mcp_sensor_config": _present(latest / "mcp-sensor-config.json"),
        "ci_events": _present(latest / "ci-events.json"),
        "telemetry_schema": _present(latest / "telemetry-schema.json"),
        "privacy_policy": _present(latest / "privacy-policy.yaml"),
        "normalized_telemetry": _present(latest / "normalized-telemetry.json"),
        "refresh_result": _present(latest / "refresh-result.json"),
        "pilot_report": _present(latest / "pilot-report.html"),
        "pilot_proof": _present(latest / "pilot-proof.json"),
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
    latest = pilot_latest(repo_root)
    checks = [
        DoctorCheck("pilot layout", True, latest.is_dir(), str(latest)),
        DoctorCheck(
            "pilot config",
            True,
            (latest / "pilot-config.yaml").is_file(),
            "observe-first runtime config",
        ),
        DoctorCheck(
            "privacy policy",
            True,
            (latest / "privacy-policy.yaml").is_file(),
            "source-free privacy policy",
        ),
        DoctorCheck(
            "integration state",
            False,
            (latest / "integration-state.json").is_file(),
            "live-shaped integrations can still be pending",
        ),
        DoctorCheck(
            "normalized telemetry",
            False,
            (latest / "normalized-telemetry.json").is_file(),
            "first refresh can populate telemetry later",
        ),
    ]
    required_ok = all(check.present for check in checks if check.required)
    return {
        "state": "ready" if required_ok else "not_initialized",
        "checks": [check.to_dict() for check in checks],
        "summary": status_summary(repo_root),
    }


def clean(repo_root: Path, *, confirm: bool = False) -> list[str]:
    base = pilot_base(repo_root)
    if not base.exists():
        return []
    resolved = base.resolve()
    expected = (repo_root / ".codetrials" / "pilot").resolve()
    if resolved != expected:
        raise ValueError(f"refusing to clean unmanaged path: {base}")
    targets = [str(base)]
    if confirm:
        shutil.rmtree(base)
    return targets


def public_safe(payload: dict[str, Any]) -> bool:
    text = json.dumps(payload, sort_keys=True, default=str).lower()
    forbidden = ("raw_diff", "raw_prompt", "raw_log", "secret_value", "source_code")
    return not any(item in text for item in forbidden)
