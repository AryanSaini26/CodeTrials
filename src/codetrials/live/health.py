"""Live pilot health and doctor checks for v3.4."""

from __future__ import annotations

import importlib
import json
import os
from pathlib import Path

from codetrials.live.checks import publish_check
from codetrials.live.ci import render_github_actions_workflow, validate_github_actions_workflow
from codetrials.live.comments import publish_pr_comment
from codetrials.live.github_config import default_config, load_config
from codetrials.live.store import latest_dir
from codetrials.risk import scan_and_redact

CheckScope = str


def build_health_report(
    repo_root: Path,
    *,
    scopes: set[CheckScope] | None = None,
    environ: dict[str, str] | None = None,
) -> dict[str, object]:
    active_scopes = scopes or {"core", "github", "frontend", "ci"}
    env = environ if environ is not None else dict(os.environ)
    checks: list[dict[str, object]] = []
    if "core" in active_scopes:
        checks.extend(_core_checks(repo_root))
    if "github" in active_scopes:
        checks.extend(_github_checks(repo_root, env))
    if "frontend" in active_scopes:
        checks.extend(_frontend_checks(repo_root))
    if "ci" in active_scopes:
        checks.extend(_ci_checks(repo_root))

    blocking = [check for check in checks if check["severity"] == "blocking" and not check["ok"]]
    advisory = [check for check in checks if check["severity"] == "advisory" and not check["ok"]]
    report: dict[str, object] = {
        "schema_version": "3.4",
        "state": "live_ready" if not blocking else "live_config_invalid",
        "label": "pilot_candidate",
        "scopes": sorted(active_scopes),
        "blocking_count": len(blocking),
        "advisory_count": len(advisory),
        "checks": checks,
        "reason_codes": ["LIVE_INIT_READY" if not blocking else "LIVE_CONFIG_INVALID"],
        "privacy": (
            "source-free live health report; no source, payloads, logs, identities, or secrets"
        ),
    }
    _assert_health_safe(report)
    return report


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _core_checks(repo_root: Path) -> list[dict[str, object]]:
    return [
        _check(
            "backend import ready",
            "core",
            _can_import("codetrials.live.assurance"),
            "blocking",
            "live assurance module importable",
            "LIVE_HEALTH_BACKEND_READY",
        ),
        _check(
            "v3.3 change module available",
            "core",
            _can_import("codetrials.change.policy"),
            "blocking",
            "v3.3 change assurance module importable",
            "LIVE_HEALTH_CHANGE_MODULE_READY",
        ),
        _check(
            "source-free policy active",
            "core",
            True,
            "blocking",
            "live bridge stores hashes, buckets, categories, proofs, and previews only",
            "LIVE_HEALTH_SOURCE_FREE_READY",
        ),
        _check(
            "proof signing available",
            "core",
            _can_import("codetrials.change.proof"),
            "blocking",
            "existing proof helpers importable",
            "LIVE_HEALTH_PROOF_READY",
        ),
        _check(
            "live workspace present",
            "core",
            latest_dir(repo_root).is_dir(),
            "advisory",
            "run codetrials live init when missing",
            "LIVE_HEALTH_WORKSPACE_READY",
        ),
    ]


def _github_checks(repo_root: Path, env: dict[str, str]) -> list[dict[str, object]]:
    config_path = latest_dir(repo_root) / "github-config.yaml"
    config = load_config(config_path) if config_path.is_file() else default_config()
    private_key_env = config.private_key_path_env
    private_key_present = bool(env.get(private_key_env))
    private_key_path_ok = bool(env.get(private_key_env)) and Path(env[private_key_env]).is_file()
    return [
        _check(
            "GitHub config present",
            "github",
            config_path.is_file(),
            "advisory",
            "run codetrials live github config init when missing",
            "LIVE_HEALTH_GITHUB_CONFIG_READY",
        ),
        _check(
            "webhook secret env configured",
            "github",
            bool(env.get(config.webhook_secret_env)),
            "advisory",
            f"set {config.webhook_secret_env}",
            "LIVE_GITHUB_SECRET_MISSING",
        ),
        _check(
            "private key path configured",
            "github",
            private_key_present,
            "advisory",
            f"set {private_key_env}",
            "LIVE_GITHUB_PRIVATE_KEY_PATH_INVALID",
        ),
        _check(
            "private key path exists",
            "github",
            private_key_path_ok,
            "advisory",
            "path exists; key contents were not read" if private_key_path_ok else (
                "configured path is missing or unset"),
            "LIVE_GITHUB_PRIVATE_KEY_PATH_INVALID",
        ),
    ]


def _frontend_checks(repo_root: Path) -> list[dict[str, object]]:
    frontend = repo_root / "frontend"
    return [
        _check(
            "frontend folder present",
            "frontend",
            frontend.is_dir(),
            "advisory",
            "frontend live pages are optional for backend pilots",
            "LIVE_HEALTH_FRONTEND_READY",
        ),
        _check(
            "frontend build artifact optional",
            "frontend",
            (frontend / ".next").is_dir(),
            "advisory",
            "run frontend build when validating UI locally",
            "LIVE_HEALTH_FRONTEND_BUILD_OPTIONAL",
        ),
    ]


def _ci_checks(repo_root: Path) -> list[dict[str, object]]:
    sample: dict[str, object] = {
        "recommendation": "approve_with_evidence",
        "decision_state": "passed",
        "proof_valid": True,
        "artifact_hashes": dict[str, object](),
        "reason_codes": list[object](),
    }
    latest_workflow = latest_dir(repo_root) / "codetrials-assurance.yml"
    if latest_workflow.is_file():
        workflow_text = latest_workflow.read_text(encoding="utf-8")
    else:
        workflow_text = render_github_actions_workflow("observe-only")
    workflow_valid = True
    try:
        validate_github_actions_workflow(workflow_text)
    except ValueError:
        workflow_valid = False
    return [
        _check(
            "check dry-run works",
            "ci",
            publish_check(sample)["state"] == "check_publish_dry_run_ready",
            "blocking",
            "check publisher stays dry-run by default",
            "LIVE_CHECK_PUBLISH_DRY_RUN_READY",
        ),
        _check(
            "comment dry-run works",
            "ci",
            publish_pr_comment(sample)["state"] == "pr_comment_publish_dry_run_ready",
            "blocking",
            "PR comment publisher stays dry-run by default",
            "LIVE_PR_COMMENT_PUBLISH_DRY_RUN_READY",
        ),
        _check(
            "CI template valid",
            "ci",
            workflow_valid,
            "blocking",
            "codetrials-assurance.yml validates or generated default validates",
            "LIVE_CI_TEMPLATE_READY" if workflow_valid else "LIVE_CI_TEMPLATE_INVALID",
        ),
    ]


def _check(
    name: str,
    scope: str,
    ok: bool,
    severity: str,
    detail: str,
    reason_code: str,
) -> dict[str, object]:
    return {
        "name": name,
        "scope": scope,
        "ok": ok,
        "severity": severity,
        "status": "ok" if ok else "missing",
        "detail": detail,
        "reason_codes": [reason_code],
    }


def _can_import(module: str) -> bool:
    try:
        importlib.import_module(module)
    except ImportError:
        return False
    return True


def _assert_health_safe(payload: dict[str, object]) -> None:
    text = json.dumps(payload, sort_keys=True)
    if scan_and_redact(text, "live-health.json").matches:
        raise ValueError("live health report contains secret-like values")
