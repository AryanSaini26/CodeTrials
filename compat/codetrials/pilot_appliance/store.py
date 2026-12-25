"""Local persistence for the Pilot Appliance and Assessment areas.

Two source-free stores under ``.codetrials/pilot-appliance`` and ``.codetrials/assessment``. Both
use the same generic layout helpers (latest-pointer artifacts under ``latest/``; keyed records under
record-kind directories). Public-safe projections only; no source, diffs, prompts, logs, traces,
tool i/o, paths, repo/branch/org names, URLs, emails, usernames, secrets, tokens, private keys,
webhook URLs, or connector identifiers.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import cast

# --- Pilot appliance layout --------------------------------------------------

PILOT_AREA = "pilot-appliance"
PILOT_LATEST_FILES: tuple[str, ...] = (
    "pilot-appliance-config.yaml",
    "compose-validation.json",
    "env-validation.json",
    "pilot-health.json",
    "fresh-clone-test.json",
    "pilot-readiness.json",
)
PILOT_RECORD_KINDS: tuple[str, ...] = (
    "compose", "env", "health", "fresh-clone", "reports", "demos", "benchmarks")

# --- Assessment layout -------------------------------------------------------

ASSESSMENT_AREA = "assessment"
ASSESSMENT_LATEST_FILES: tuple[str, ...] = (
    "assessment-config.yaml",
    "assessment-scope.yaml",
    "connection-plan.json",
    "connection-doctor.json",
    "assessment-run.json",
    "assessment-findings.json",
    "finding-review-state.json",
    "remediation-roadmap.md",
    "assessment-evidence-bundle.json",
    "assessment-proof.json",
    "assessment-report.html",
    "assessment-report.md",
    "executive-summary.html",
    "executive-summary.md",
    "pilot-success-summary.html",
    "continuous-monitoring-proposal.md",
    "pilot-success-metrics.json",
)
ASSESSMENT_RECORD_KINDS: tuple[str, ...] = (
    "scope", "connectors", "runs", "findings", "reviews", "remediation", "evidence", "proofs",
    "reports", "security-review", "success", "demos", "benchmarks")


@dataclass(frozen=True, slots=True)
class Store:
    area: str
    latest_files: tuple[str, ...]
    record_kinds: tuple[str, ...]

    def base_dir(self, repo_root: Path) -> Path:
        return repo_root / ".codetrials" / self.area

    def latest_dir(self, repo_root: Path) -> Path:
        return self.base_dir(repo_root) / "latest"

    def init_layout(self, repo_root: Path) -> Path:
        base = self.base_dir(repo_root)
        (base / "latest").mkdir(parents=True, exist_ok=True)
        (base / "latest" / "reports").mkdir(parents=True, exist_ok=True)
        (base / "reports").mkdir(parents=True, exist_ok=True)
        for kind in self.record_kinds:
            (base / kind).mkdir(parents=True, exist_ok=True)
        return base

    def is_initialized(self, repo_root: Path) -> bool:
        return self.latest_dir(repo_root).is_dir()

    def save_latest(self, repo_root: Path, name: str, payload: object) -> Path:
        self.latest_dir(repo_root).mkdir(parents=True, exist_ok=True)
        path = self.latest_dir(repo_root) / name
        if name.endswith((".yaml", ".yml", ".jsonl", ".md", ".html", ".dot")) and isinstance(
            payload, str):
            path.write_text(payload, encoding="utf-8")
        else:
            path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return path

    def load_latest(self, repo_root: Path, name: str) -> object | None:
        path = self.latest_dir(repo_root) / name
        if not path.is_file():
            return None
        if name.endswith((".yaml", ".yml", ".jsonl", ".md", ".html", ".dot")):
            return path.read_text(encoding="utf-8")
        return json.loads(path.read_text(encoding="utf-8"))

    def save_record(self, repo_root: Path, kind: str, key: str, payload: object) -> Path:
        directory = self.base_dir(repo_root) / kind
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{key}.json"
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        (directory / "latest.json").write_text(json.dumps({"key": key}) + "\n", encoding="utf-8")
        return path

    def status_summary(self, repo_root: Path) -> dict[str, object]:
        summary: dict[str, object] = {"initialized": self.is_initialized(repo_root)}
        for name in self.latest_files:
            summary[name] = (self.latest_dir(repo_root) / name).is_file()
        for kind in self.record_kinds:
            directory = self.base_dir(repo_root) / kind
            summary[kind] = (
                len([p for p in directory.glob("*.json") if p.name != "latest.json"])
                if directory.is_dir() else 0)
        return summary

    def clean(self, repo_root: Path, *, confirm: bool) -> list[str]:
        base = self.base_dir(repo_root)
        if not base.is_dir():
            return []
        targets = [p.name for p in sorted(base.iterdir())]
        if confirm:
            shutil.rmtree(base)
        return targets


PILOT_STORE = Store(PILOT_AREA, PILOT_LATEST_FILES, PILOT_RECORD_KINDS)
ASSESSMENT_STORE = Store(ASSESSMENT_AREA, ASSESSMENT_LATEST_FILES, ASSESSMENT_RECORD_KINDS)


def repo_ref_hash(repo_root: Path) -> str:
    return hashlib.sha256(str(repo_root.resolve()).encode("utf-8")).hexdigest()


_PILOT_DOCTOR: tuple[tuple[str, str, bool], ...] = (
    ("pilot appliance config", "pilot-appliance-config.yaml", False),
    ("compose validation", "compose-validation.json", False),
    ("env validation", "env-validation.json", False),
    ("pilot health", "pilot-health.json", False),
)

_ASSESSMENT_DOCTOR: tuple[tuple[str, str, bool], ...] = (
    ("assessment scope", "assessment-scope.yaml", True),
    ("connection plan", "connection-plan.json", False),
    ("assessment run", "assessment-run.json", False),
    ("assessment findings", "assessment-findings.json", False),
    ("assessment proof", "assessment-proof.json", False),
)


def _doctor(store: Store, repo_root: Path, artifacts: tuple[tuple[str, str, bool], ...],
            healthy: str, insufficient: str) -> dict[str, object]:
    initialized = store.is_initialized(repo_root)
    checks: list[dict[str, object]] = []
    required_missing = 0
    for name, artifact, required in artifacts:
        present = (store.latest_dir(repo_root) / artifact).is_file()
        if required and not present:
            required_missing += 1
        checks.append({
            "name": name, "artifact": artifact, "required": required, "present": present})
    state = healthy if initialized and not required_missing else insufficient
    return {
        "initialized": initialized, "state": state,
        "required_missing": required_missing, "checks": checks}


def pilot_doctor(repo_root: Path) -> dict[str, object]:
    return _doctor(
        PILOT_STORE, repo_root, _PILOT_DOCTOR, "pilot_ready", "pilot_insufficient_evidence")


def assessment_doctor(repo_root: Path) -> dict[str, object]:
    return _doctor(
        ASSESSMENT_STORE, repo_root, _ASSESSMENT_DOCTOR, "assessment_ready", "assessment_blocked")


def latest_dict(store: Store, repo_root: Path, name: str) -> dict[str, object] | None:
    payload = store.load_latest(repo_root, name)
    return cast("dict[str, object]", payload) if isinstance(payload, dict) else None
