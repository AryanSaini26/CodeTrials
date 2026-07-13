"""Managed local storage for the v3.5 MCP Trust Fabric."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from codetrials.mcp_trust.privacy import assert_mcp_public_artifact

LATEST_FILES: tuple[str, ...] = (
    "mcp-trust-config.yaml",
    "mcp-local-discovery.json",
    "mcp-inventory.json",
    "normalized-mcp-inventory.json",
    "mcp-auth-posture.json",
    "mcp-oauth-posture.json",
    "tool-descriptor-risk.json",
    "tool-drift-risk.json",
    "tool-permission-risk.json",
    "capability-attestation.json",
    "mcp-trust-policy.yaml",
    "mcp-policy-decision.json",
    "mcp-bom.json",
    "mcp-trust-evidence-bundle.json",
    "mcp-trust-proof.json",
    "mcp-trust-report.html",
    "mcp-trust-report.md",
    "mcp-trust-pr-comment.md",
    "mcp-trust-check.json",
    "gateway-mcp-feed.json",
    "change-mcp-feed.json",
    "trust-mcp-feed.json",
    "live-mcp-feed.json",
    "adr-mcp-feed.json",
    "mcp-trust-privacy-check.json",
)

RECORD_KINDS: tuple[str, ...] = (
    "inventory",
    "auth",
    "oauth",
    "descriptors",
    "drift",
    "permissions",
    "policies",
    "bom",
    "evidence",
    "proofs",
    "reports",
    "feeds",
    "privacy",
    "demos",
    "benchmarks",
)


def base_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "mcp-trust"


def latest_dir(repo_root: Path) -> Path:
    return base_dir(repo_root) / "latest"


def init_layout(repo_root: Path) -> Path:
    base = base_dir(repo_root)
    latest = latest_dir(repo_root)
    (latest / "reports").mkdir(parents=True, exist_ok=True)
    for kind in RECORD_KINDS:
        (base / kind).mkdir(parents=True, exist_ok=True)
    return base


def is_initialized(repo_root: Path) -> bool:
    return latest_dir(repo_root).is_dir()


def save_latest(repo_root: Path, name: str, payload: object) -> Path:
    assert_mcp_public_artifact(payload, source=name)
    latest_dir(repo_root).mkdir(parents=True, exist_ok=True)
    path = latest_dir(repo_root) / name
    if name.endswith((".yaml", ".yml", ".md", ".html", ".jsonl")) and isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def load_latest(repo_root: Path, name: str) -> object | None:
    path = latest_dir(repo_root) / name
    if not path.is_file():
        return None
    if name.endswith((".yaml", ".yml", ".md", ".html", ".jsonl")):
        return path.read_text(encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def status_summary(repo_root: Path) -> dict[str, object]:
    summary: dict[str, object] = {"initialized": is_initialized(repo_root)}
    for name in LATEST_FILES:
        summary[name] = (latest_dir(repo_root) / name).is_file()
    for kind in RECORD_KINDS:
        directory = base_dir(repo_root) / kind
        summary[kind] = len(list(directory.iterdir())) if directory.is_dir() else 0
    return summary


def doctor(repo_root: Path) -> dict[str, object]:
    initialized = is_initialized(repo_root)
    config_present = (latest_dir(repo_root) / "mcp-trust-config.yaml").is_file()
    checks = [
        {
            "name": "mcp trust workspace",
            "required": True,
            "present": initialized,
            "detail": (
                ".codetrials/mcp-trust/latest exists"
                if initialized
                else "run codetrials mcp-trust init"
            ),
        },
        {
            "name": "mcp trust config",
            "required": False,
            "present": config_present,
            "detail": (
                "mcp-trust-config.yaml present"
                if config_present
                else "run codetrials mcp-trust config init"
            ),
        },
        {
            "name": "live discovery default",
            "required": True,
            "present": True,
            "detail": "live discovery/assessment stays dry-run and confirm-gated",
        },
    ]
    required_missing = sum(
        1 for check in checks if bool(check["required"]) and not bool(check["present"])
    )
    state = (
        "mcp_trust_ready"
        if initialized and required_missing == 0
        else "mcp_trust_init_required"
    )
    return {
        "schema_version": "3.5",
        "state": state,
        "initialized": initialized,
        "required_missing": required_missing,
        "checks": checks,
        "label": "pilot_candidate",
        "privacy": "source-free MCP Trust workspace doctor; no raw MCP content or secrets",
        "reason_codes": ["MCP_TRUST_INIT_READY"] if initialized else ["MCP_INVENTORY_INVALID"],
    }


def clean(repo_root: Path, *, confirm: bool) -> list[str]:
    base = base_dir(repo_root)
    if not base.is_dir():
        return []
    targets = [p.name for p in sorted(base.iterdir())]
    if confirm:
        shutil.rmtree(base)
    return targets
