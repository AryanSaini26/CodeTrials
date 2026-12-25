"""Tiny local Python SDK for TrustOps v4.5."""

from __future__ import annotations

from pathlib import Path

from codetrials.trustops.demo import run_demo
from codetrials.trustops.readiness import (
    overall_status,
    trustops_readiness,
    trustops_readiness_summary,
)
from codetrials.trustops.storage import TrustOpsWorkspace


class TrustOpsClient:
    """Local source-free SDK facade; no network calls."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root
        self.workspace = TrustOpsWorkspace(repo_root)

    def init(self) -> dict[str, object]:
        return self.workspace.init(profile="fixture").to_public_dict()

    def status(self) -> dict[str, object]:
        return self.workspace.status().to_public_dict()

    def readiness(self) -> dict[str, object]:
        checks = trustops_readiness(self.repo_root)
        return {
            "schema_version": "4.5",
            "overall_mode": overall_status(self.repo_root, checks),
            "summary": trustops_readiness_summary(checks),
            "privacy": "source-free TrustOps SDK readiness result",
        }

    def demo(self) -> dict[str, object]:
        return run_demo(self.repo_root, write_package=False)

