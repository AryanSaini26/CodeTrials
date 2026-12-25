"""Local persistence for the Agent Trust Exchange (``.codetrials/exchange``).

Latest-pointer artifacts live under ``latest/``; keyed records live under record-kind directories.
Mirrors the Contracts/Control Tower stores exactly. Public-safe projections only; no raw prompts,
tool arguments, source, diffs, repo/branch/org names, URLs, identities, emails, secrets, tokens, or
raw credentials.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import cast

LATEST_FILES: tuple[str, ...] = (
    "config.yaml",
    "trust-bundle.json",
    "assurance-passport.json",
    "admission-request.json",
    "exchange-decision.json",
    "action-permit.json",
    "exchange-receipt.json",
    "relying-party-policy.yaml",
    "revocations.json",
    "exchange-report.html",
    "exchange-report.md",
)

RECORD_KINDS: tuple[str, ...] = (
    "config",
    "issuers",
    "trust-bundles",
    "passports",
    "requests",
    "decisions",
    "permits",
    "receipts",
    "policies",
    "revocations",
    "reports",
    "proofs",
    "demos",
    "benchmarks",
    # v4.3 External Agent Trust Pilot Runtime record kinds.
    "replay",
    "pilot",
    "metrics",
)


def base_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "exchange"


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


def latest_dict(repo_root: Path, name: str) -> dict[str, object] | None:
    payload = load_latest(repo_root, name)
    return cast("dict[str, object]", payload) if isinstance(payload, dict) else None


def save_record(repo_root: Path, kind: str, key: str, payload: object) -> Path:
    directory = base_dir(repo_root) / kind
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{key}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (directory / "latest.json").write_text(json.dumps({"key": key}) + "\n", encoding="utf-8")
    return path


def load_record(repo_root: Path, kind: str, key: str) -> object | None:
    if key == "latest":
        resolved = latest_key(repo_root, kind)
        if resolved is None:
            return None
        key = resolved
    path = base_dir(repo_root) / kind / f"{key}.json"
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


def list_records(repo_root: Path, kind: str) -> list[str]:
    directory = base_dir(repo_root) / kind
    if not directory.is_dir():
        return []
    return sorted(p.stem for p in directory.glob("*.json") if p.name != "latest.json")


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
    ("trust bundle", "trust-bundle.json", False),
    ("assurance passport", "assurance-passport.json", False),
    ("relying-party policy", "relying-party-policy.yaml", False),
    ("exchange decision", "exchange-decision.json", False),
    ("exchange receipt", "exchange-receipt.json", False),
)


def doctor(repo_root: Path) -> dict[str, object]:
    """Diagnose an exchange workspace: which artifacts exist and whether it is ready."""
    initialized = is_initialized(repo_root)
    checks: list[dict[str, object]] = []
    required_missing = 0
    for name, artifact, required in _DOCTOR_ARTIFACTS:
        present = (latest_dir(repo_root) / artifact).is_file()
        if required and not present:
            required_missing += 1
        checks.append({
            "name": name, "artifact": artifact, "required": required, "present": present})
    state = "ready" if initialized and not required_missing else "insufficient_evidence"
    return {
        "initialized": initialized, "state": state,
        "required_missing": required_missing, "checks": checks}
