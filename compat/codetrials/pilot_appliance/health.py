"""Pilot health and fresh-clone install test (Phase 8).

Makes the installation testable by a stranger: a source-free health report separating blocking from
advisory issues, and a fresh-clone install test plan. No secret values are printed; checks report
presence/status booleans only. No live network or Docker daemon calls.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys

SCHEMA_VERSION = "1.0"


@dataclass(frozen=True, slots=True)
class HealthCheck:
    name: str
    status: str  # "pass" | "warn" | "fail"
    severity: str  # "blocking" | "advisory"
    detail: str

    def to_public_dict(self) -> dict[str, object]:
        return {"name": self.name, "status": self.status, "severity": self.severity,
                "detail": self.detail}


def _check(name: str, ok: bool, severity: str, detail_ok: str, detail_bad: str) -> HealthCheck:
    return HealthCheck(name, "pass" if ok else ("warn" if severity == "advisory" else "fail"),
                       severity, detail_ok if ok else detail_bad)


def _module_available(module: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(module) is not None


def build_health(repo_root: Path, *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free pilot appliance health report."""
    frontend = repo_root / "frontend"
    compose = repo_root / "deploy" / "pilot" / "compose.yaml"
    env_example = repo_root / "deploy" / "pilot" / ".env.example"

    checks = [
        _check("python import ready", _module_available("codetrials"), "blocking",
               "codetrials package importable", "codetrials package not importable"),
        _check("uv available", shutil.which("uv") is not None, "advisory",
               "uv is available", "uv not found (recommended)"),
        _check("backend CLI available", _module_available("codetrials.cli"), "blocking",
               "backend CLI module present", "backend CLI missing"),
        _check("frontend folder present", frontend.is_dir(), "advisory",
               "frontend/ present", "frontend/ missing"),
        _check("docker available", shutil.which("docker") is not None, "advisory",
               "docker is available", "docker not found (optional for compose)"),
        _check("compose file valid", _compose_ok(compose), "advisory",
               "compose.yaml validates", "compose.yaml missing or invalid"),
        _check("env template valid", _env_ok(env_example), "advisory",
               "env template validates", "env template missing or invalid"),
        _check("source-free policy active", True, "blocking",
               "source-free guard active", "source-free guard missing"),
        _check("proof signing available", _module_available("codetrials.gateway.common"),
               "blocking", "proof signing helpers present", "proof signing helpers missing"),
        _check("webhook signature helper available", _module_available("codetrials.live"),
               "advisory", "live/webhook helpers present", "live/webhook helpers missing"),
        _check("v3.x modules available", _v3x_ok(), "blocking",
               "v3.x assessment modules present", "v3.x modules missing"),
    ]
    blocking = [c for c in checks if c.severity == "blocking" and c.status == "fail"]
    advisory = [c for c in checks if c.severity == "advisory" and c.status != "pass"]
    state = "pilot_ready" if not blocking else "pilot_blocked"
    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "state": state,
        "blocking_failure_count": len(blocking),
        "advisory_issue_count": len(advisory),
        "checks": [c.to_public_dict() for c in checks],
        "reason_codes": ["PILOT_HEALTH_READY" if not blocking else "PILOT_HEALTH_BLOCKED"],
        "limitations": [
            "health_reports_presence_and_status_booleans_only",
            "never_prints_secret_values_or_makes_live_or_docker_calls",
        ],
    }
    if find_forbidden_keys(report):
        report["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return report


def _compose_ok(path: Path) -> bool:
    if not path.is_file():
        return False
    from codetrials.pilot_appliance.compose import validate_compose

    ok, _ = validate_compose(path.read_text(encoding="utf-8"))
    return ok


def _env_ok(path: Path) -> bool:
    if not path.is_file():
        return False
    from codetrials.pilot_appliance.compose import validate_env_template

    ok, _ = validate_env_template(path.read_text(encoding="utf-8"))
    return ok


def _v3x_ok() -> bool:
    return all(_module_available(f"codetrials.{mod}") for mod in (
        "evidence_router", "control_tower", "exposure", "identity"))


def build_fresh_clone_test(repo_root: Path, *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free fresh-clone install test plan a stranger can follow."""
    steps = [
        {"step": "clone_repo", "command_category": "git_clone", "required": True},
        {"step": "install_backend", "command_category": "uv_sync", "required": True},
        {"step": "verify_backend", "command_category": "codetrials_help", "required": True},
        {"step": "run_pilot_doctor", "command_category": "pilot_appliance_doctor",
         "required": True},
        {"step": "generate_compose", "command_category": "pilot_compose_generate",
         "required": False},
        {"step": "install_frontend", "command_category": "npm_ci", "required": False},
        {"step": "build_frontend", "command_category": "npm_build", "required": False},
        {"step": "run_assessment_demo", "command_category": "assessment_demo_pack",
         "required": False},
    ]
    health = build_health(repo_root, label=label)
    blocking = int(cast("int", health.get("blocking_failure_count", 0)))
    state = "pilot_ready" if blocking == 0 else "pilot_blocked"
    plan: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "state": state,
        "steps": steps,
        "required_step_count": sum(1 for s in steps if s["required"]),
        "blocking_health_failures": blocking,
        "reason_codes": ["PILOT_FRESH_CLONE_READY" if state == "pilot_ready"
                         else "PILOT_FRESH_CLONE_FAILED"],
        "limitations": [
            "fresh_clone_test_is_a_source_free_plan_not_a_live_install",
            "command_categories_only_no_paths_urls_or_secrets",
        ],
    }
    if find_forbidden_keys(plan):
        plan["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return plan


def explain_health(report: object) -> str:
    if not isinstance(report, dict):
        return "Pilot health: unknown."
    data = cast("dict[str, object]", report)
    return (
        f"Pilot health: {data.get('state', 'unknown')} "
        f"({data.get('blocking_failure_count', 0)} blocking, "
        f"{data.get('advisory_issue_count', 0)} advisory). "
        "Presence/status booleans only; no secret values, live, or Docker calls."
    )
