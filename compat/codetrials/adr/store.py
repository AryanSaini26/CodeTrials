"""Local persistence for Agent Detection & Response (``.codetrials/adr``).

Latest-pointer artifacts live under ``latest/``; keyed records live under record-kind directories.
Mirrors the Enterprise/Gateway/Red Team stores exactly. Public-safe projections only; no secrets or
private data.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import cast

LATEST_FILES: tuple[str, ...] = (
    "telemetry-manifest.json",
    "enterprise-telemetry.json",
    "gateway-telemetry.json",
    "redteam-telemetry.json",
    "skillchain-telemetry.json",
    "workgraph-telemetry.json",
    "agentops-telemetry.json",
    "github-telemetry.json",
    "mcp-telemetry.json",
    "ci-telemetry.json",
    "agent-sessions.json",
    "detection-pack.yaml",
    "detection-results.json",
    "correlation-graph.json",
    "adr-incidents.json",
    "risk-score.json",
    "investigation-timeline.json",
    "response-plan.json",
    "response-dry-run.json",
    "response-result.json",
    "adr-evidence.json",
    "adr-proof.json",
    "metrics.json",
)

RECORD_KINDS: tuple[str, ...] = (
    "telemetry",
    "sessions",
    "detections",
    "incidents",
    "investigations",
    "responses",
    "exports",
    "proofs",
    "demo-fixtures",
)


def base_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "adr"


def latest_dir(repo_root: Path) -> Path:
    return base_dir(repo_root) / "latest"


def init_layout(repo_root: Path) -> Path:
    base = base_dir(repo_root)
    (base / "latest").mkdir(parents=True, exist_ok=True)
    (base / "latest" / "reports").mkdir(parents=True, exist_ok=True)
    for kind in RECORD_KINDS:
        (base / kind).mkdir(parents=True, exist_ok=True)
    return base


def is_initialized(repo_root: Path) -> bool:
    return latest_dir(repo_root).is_dir()


def save_latest(repo_root: Path, name: str, payload: object) -> Path:
    latest_dir(repo_root).mkdir(parents=True, exist_ok=True)
    path = latest_dir(repo_root) / name
    if name.endswith((".yaml", ".yml", ".jsonl", ".md", ".html", ".sigma")) and isinstance(
        payload, str
    ):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_latest(repo_root: Path, name: str) -> object | None:
    path = latest_dir(repo_root) / name
    if not path.is_file():
        return None
    if name.endswith((".yaml", ".yml", ".jsonl", ".md", ".html", ".sigma")):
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
        json.dumps({"key": key}) + "\n", encoding="utf-8"
    )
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


def list_records(repo_root: Path, kind: str) -> list[object]:
    directory = base_dir(repo_root) / kind
    if not directory.is_dir():
        return []
    records: list[object] = []
    for path in sorted(directory.glob("*.json")):
        if path.name == "latest.json":
            continue
        records.append(json.loads(path.read_text(encoding="utf-8")))
    return records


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
            if directory.is_dir() else 0
        )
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
    ("telemetry manifest", "telemetry-manifest.json", True),
    ("agent sessions", "agent-sessions.json", True),
    ("detection results", "detection-results.json", False),
    ("correlation graph", "correlation-graph.json", False),
    ("adr incidents", "adr-incidents.json", False),
    ("risk score", "risk-score.json", False),
    ("response plan", "response-plan.json", False),
    ("adr evidence", "adr-evidence.json", False),
    ("adr proof", "adr-proof.json", False),
)


def doctor(repo_root: Path) -> dict[str, object]:
    """Diagnose an ADR workspace: which artifacts exist and whether it is ready."""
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
    state = "adr_ready" if initialized and not required_missing else "adr_telemetry_ingested"
    if not initialized:
        state = "adr_detection_failed"
    return {
        "initialized": initialized,
        "state": state,
        "required_missing": required_missing,
        "checks": checks,
    }
