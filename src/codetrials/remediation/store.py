"""Local persistence for the Verified Remediation Factory (under ``.codetrials/remediation``).

Findings, exploitability proofs, plans, attempts, verification reports, and proofs are
stored as JSON. The layout mirrors the kernel store: a per-kind directory plus ``latest``
pointers. Nothing here writes raw source, paths, secrets, or diffs — callers pass
public-safe projections; private detail goes only to the local-only ``private`` area.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import cast

SUBDIRS: tuple[str, ...] = (
    "findings",
    "normalized",
    "exploitability",
    "plans",
    "attempts",
    "verification",
    "proofs",
    "prs",
    "reports",
    "metrics",
    "private",
)


def remediation_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "remediation"


def init_layout(repo_root: Path) -> Path:
    base = remediation_dir(repo_root)
    for name in SUBDIRS:
        (base / name).mkdir(parents=True, exist_ok=True)
    return base


def is_initialized(repo_root: Path) -> bool:
    return remediation_dir(repo_root).is_dir()


def _kind_dir(repo_root: Path, kind: str) -> Path:
    path = remediation_dir(repo_root) / kind
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_record(repo_root: Path, kind: str, key: str, payload: object) -> Path:
    path = _kind_dir(repo_root, kind) / f"{key}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _set_latest(repo_root, kind, key)
    return path


def load_record(repo_root: Path, kind: str, key: str) -> object | None:
    path = _kind_dir(repo_root, kind) / f"{key}.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def list_records(repo_root: Path, kind: str) -> list[object]:
    directory = remediation_dir(repo_root) / kind
    if not directory.is_dir():
        return []
    records: list[object] = []
    for path in sorted(directory.glob("*.json")):
        if path.name == "latest.json":
            continue
        records.append(json.loads(path.read_text(encoding="utf-8")))
    return records


def _set_latest(repo_root: Path, kind: str, key: str) -> None:
    (remediation_dir(repo_root) / kind / "latest.json").write_text(
        json.dumps({"key": key}) + "\n", encoding="utf-8"
    )


def latest_key(repo_root: Path, kind: str) -> str | None:
    path = remediation_dir(repo_root) / kind / "latest.json"
    if not path.is_file():
        return None
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    key = raw.get("key")
    return str(key) if key else None


def finding_dir(repo_root: Path, finding_id: str) -> Path:
    path = remediation_dir(repo_root) / finding_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_finding_artifact(repo_root: Path, finding_id: str, name: str, payload: object) -> Path:
    path = finding_dir(repo_root, finding_id) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_finding_artifact(repo_root: Path, finding_id: str, name: str) -> object | None:
    path = finding_dir(repo_root, finding_id) / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def status_summary(repo_root: Path) -> dict[str, int]:
    summary: dict[str, int] = {}
    for kind in ("findings", "exploitability", "plans", "attempts", "verification", "proofs"):
        summary[kind] = len(list_records(repo_root, kind))
    return summary


def clean(repo_root: Path, *, confirm: bool) -> list[str]:
    """Remove the remediation store. Dry-run unless ``confirm`` is True."""
    base = remediation_dir(repo_root)
    if not base.is_dir():
        return []
    targets = [p.name for p in sorted(base.iterdir())]
    if confirm:
        shutil.rmtree(base)
    return targets
