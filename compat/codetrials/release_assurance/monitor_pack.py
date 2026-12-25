"""Post-release monitor pack generator.

Generates a public-safe monitor pack from the changed services, blast radius, and release plan:
monitor categories, SLO assertions, security assertions, and rollback triggers. The pack
contains only categories and thresholds expressed as buckets — never raw production endpoints,
dashboards, or credentials.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml

MONITOR_CATEGORIES: tuple[str, ...] = (
    "error_rate", "latency", "availability", "auth_failure_rate", "payment_failure_rate",
    "security_validation_regression", "secret_leak_signal", "egress_anomaly",
    "dependency_error", "database_error",
)


@dataclass(frozen=True, slots=True)
class MonitorPack:
    pack_id: str
    release_candidate_id: str
    monitors: tuple[str, ...]
    slo_assertions: tuple[str, ...]
    security_assertions: tuple[str, ...]
    rollback_triggers: tuple[str, ...]

    def manifest(self) -> dict[str, object]:
        return {
            "pack_id": self.pack_id,
            "release_candidate_id": self.release_candidate_id,
            "monitor_count": len(self.monitors),
            "monitors": list(self.monitors),
        }


def build_monitor_pack(
    candidate: dict[str, object], blast: dict[str, object], plan: dict[str, object]
) -> MonitorPack:
    monitors: list[str] = ["error_rate", "latency", "availability"]
    security: list[str] = ["security_validation_regression", "secret_leak_signal"]
    rollback: list[str] = ["error_rate_spike", "security_validation_regression"]
    slo: list[str] = ["error_rate within baseline bucket", "latency within baseline bucket"]

    if bool(blast.get("payment_changed")):
        monitors.append("payment_failure_rate")
        rollback.append("payment_failure_spike")
        slo.append("payment_failure_rate within baseline bucket")
    if bool(blast.get("auth_changed")):
        monitors.append("auth_failure_rate")
        rollback.append("auth_failure_spike")
        slo.append("auth_failure_rate within baseline bucket")
    if bool(blast.get("public_api_changed")):
        monitors.append("availability")
    if bool(blast.get("database_migration_changed")):
        monitors.append("database_error")
        rollback.append("database_error_spike")
    if cast("list[object]", blast.get("dependencies_changed", [])):
        monitors.append("dependency_error")
    monitors.append("egress_anomaly")

    monitors = sorted(set(monitors))
    seed = f"{candidate.get('release_candidate_id', '')}:{','.join(monitors)}"
    return MonitorPack(
        pack_id=f"ctmon_{hashlib.sha256(seed.encode()).hexdigest()[:12]}",
        release_candidate_id=str(candidate.get("release_candidate_id", "")),
        monitors=tuple(monitors),
        slo_assertions=tuple(slo),
        security_assertions=tuple(security),
        rollback_triggers=tuple(dict.fromkeys(rollback)),
    )


def write_monitor_pack(pack: MonitorPack, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifest.json").write_text(
        json.dumps(pack.manifest(), indent=2) + "\n", encoding="utf-8")
    (out_dir / "monitors.yaml").write_text(
        yaml.safe_dump({"monitors": list(pack.monitors)}, sort_keys=False), encoding="utf-8")
    (out_dir / "slo-assertions.yaml").write_text(
        yaml.safe_dump({"slo_assertions": list(pack.slo_assertions)}, sort_keys=False),
        encoding="utf-8")
    (out_dir / "security-assertions.yaml").write_text(
        yaml.safe_dump({"security_assertions": list(pack.security_assertions)}, sort_keys=False),
        encoding="utf-8")
    (out_dir / "rollback-triggers.yaml").write_text(
        yaml.safe_dump({"rollback_triggers": list(pack.rollback_triggers)}, sort_keys=False),
        encoding="utf-8")
    (out_dir / "README.md").write_text(
        "# Post-release monitor pack\n\n"
        "Monitor categories and rollback triggers for this release. Categories and buckets only; "
        "no raw production endpoints, dashboards, logs, or credentials.\n",
        encoding="utf-8")
    return out_dir


_REQUIRED_FILES: tuple[str, ...] = (
    "manifest.json", "monitors.yaml", "slo-assertions.yaml",
    "security-assertions.yaml", "rollback-triggers.yaml", "README.md",
)


def validate_monitor_pack(out_dir: Path) -> list[str]:
    problems: list[str] = []
    for name in _REQUIRED_FILES:
        if not (out_dir / name).is_file():
            problems.append(f"missing {name}")
    manifest_path = out_dir / "manifest.json"
    if manifest_path.is_file():
        manifest = cast("dict[str, object]",
                        json.loads(manifest_path.read_text(encoding="utf-8")))
        if not manifest.get("monitors"):
            problems.append("manifest has no monitors")
    return problems


def explain_monitor_pack(out_dir: Path) -> str:
    manifest_path = out_dir / "manifest.json"
    if not manifest_path.is_file():
        return "No monitor pack manifest found.\n"
    manifest = cast("dict[str, object]", json.loads(manifest_path.read_text(encoding="utf-8")))
    monitors = cast("list[object]", manifest.get("monitors", []))
    lines = ["# Monitor pack", "", f"Pack: {manifest.get('pack_id')}", "", "## Monitors"]
    lines += [f"- {m}" for m in monitors]
    lines.append("")
    return "\n".join(lines)
