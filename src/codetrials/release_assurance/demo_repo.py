"""Release demo repository and fixture generator.

Generates small, deterministic service repositories and release fixtures (PR header + evidence
references + optional telemetry) for demos and end-to-end runs. Everything is safe, synthetic,
public-safe content; no external service is contacted and no real deployment exists.
"""

from __future__ import annotations

import json
from pathlib import Path

TEMPLATES: tuple[str, ...] = (
    "payment-service", "auth-service", "public-api-service", "dependency-change-service",
    "safe-docs-service", "database-migration-service", "feature-flag-service",
)

SCENARIOS: tuple[str, ...] = (
    "ai-payment-regression", "missing-monitor-pack", "ai-auth-approval",
    "safe-docs", "post-release-security-regression",
)


def _write(base: Path, files: dict[str, str]) -> None:
    for relative, content in files.items():
        path = base / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def _service_files(template: str) -> dict[str, str]:
    readme = f"# Demo: {template} (synthetic; not for deployment)\n"
    if template == "payment-service":
        return {
            "app/payments.py": "def capture(payment_id):\n    return charge(payment_id)\n",
            "README.md": readme,
        }
    if template == "auth-service":
        return {
            "app/auth.py": "def login(token):\n    return verify(token)\n",
            "README.md": readme,
        }
    if template == "public-api-service":
        return {"app/api.py": "def handler(req):\n    return ok(req)\n", "README.md": readme}
    if template == "dependency-change-service":
        return {
            "requirements.txt": "requests==2.31.0\n",
            "app/client.py": "import requests\n",
            "README.md": readme,
        }
    if template == "safe-docs-service":
        return {"docs/guide.md": "# Guide\n", "README.md": readme}
    if template == "database-migration-service":
        return {
            "migrations/0001_init.sql": "CREATE TABLE t (id INT);\n",
            "README.md": readme,
        }
    if template == "feature-flag-service":
        return {
            "app/flags.py": "FLAGS = {'new_path': False}\n",
            "README.md": readme,
        }
    raise ValueError(f"unknown template: {template}")


def create_demo_repo(template: str, out_dir: Path) -> Path:
    if template not in TEMPLATES:
        raise ValueError(f"unknown template: {template}")
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(out_dir, _service_files(template))
    return out_dir


def _evidence(*, full: bool = True, drop: tuple[str, ...] = ()) -> dict[str, object]:
    base: dict[str, object] = {
        "acv_package": {"present": True, "hash": "sha256:acv"},
        "ai_sbom": {"present": True, "hash": "sha256:sbom"},
        "policy_proof": {"present": True, "hash": "sha256:policy", "verified": True},
        "context_proof": {"present": True, "hash": "sha256:context", "verified": True},
        "kernel_proof": {"present": True, "hash": "sha256:kernel", "verified": True},
        "validation_proof": {"present": True, "hash": "sha256:val", "verified": True},
        "pr_firewall_result": {"present": True, "decision": "allow"},
        "test_results": {"present": True, "passed": True, "coverage_bucket": "medium"},
        "codeowners_approvals": {"present": True, "approved": True, "owner_category": "payments"},
        "agent_passport": {"present": True, "trust_bucket": "medium"},
        "release_history": {"present": True, "prior_releases_bucket": "high"},
    }
    for kind in drop:
        base[kind] = {"present": False}
    return base


def build_demo_fixture(scenario: str) -> dict[str, object]:
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    if scenario == "ai-payment-regression":
        return {
            "pr": {
                "source": "github_pr", "change_type": "ai_generated", "agent_category": "claude",
                "base_sha": "a" * 40, "head_sha": "b" * 40, "files_changed": 9,
                "lines_changed": 410, "routes_touched": ["payment", "payment", "api"],
                "sensitive_domains": ["payments"], "dependencies_changed": ["stripe"],
                "feature_flag": "payments_v2", "rollback_available": True,
            },
            "evidence": _evidence(),
            "telemetry": "payment-regression",
        }
    if scenario == "missing-monitor-pack":
        return {
            "pr": {
                "source": "github_pr", "change_type": "ai_generated", "agent_category": "claude",
                "base_sha": "c" * 40, "head_sha": "d" * 40, "files_changed": 6,
                "lines_changed": 200, "routes_touched": ["payment"],
                "sensitive_domains": ["payments"], "rollback_available": True,
            },
            "evidence": _evidence(),
        }
    if scenario == "ai-auth-approval":
        return {
            "pr": {
                "source": "github_pr", "change_type": "ai_generated", "agent_category": "claude",
                "base_sha": "e" * 40, "head_sha": "f" * 40, "files_changed": 14,
                "lines_changed": 500, "routes_touched": ["auth", "admin"],
                "sensitive_domains": ["auth"], "rollback_available": True,
            },
            "evidence": _evidence(drop=()),
        }
    if scenario == "post-release-security-regression":
        return {
            "pr": {
                "source": "github_pr", "change_type": "ai_generated", "agent_category": "claude",
                "base_sha": "1" * 40, "head_sha": "2" * 40, "files_changed": 12,
                "lines_changed": 320, "routes_touched": ["auth"],
                "sensitive_domains": ["auth"], "rollback_available": True,
            },
            "evidence": _evidence(),
            "telemetry": "security-regression",
        }
    # safe-docs
    return {
        "pr": {
            "source": "github_pr", "change_type": "ai_generated", "agent_category": "claude",
            "base_sha": "3" * 40, "head_sha": "4" * 40, "files_changed": 2,
            "lines_changed": 20, "routes_touched": [], "sensitive_domains": [],
            "rollback_available": True,
        },
        "evidence": _evidence(),
    }


def create_demo_fixture(scenario: str, out_dir: Path) -> Path:
    fixture = build_demo_fixture(scenario)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{scenario}.json"
    path.write_text(json.dumps(fixture, indent=2) + "\n", encoding="utf-8")
    return path
