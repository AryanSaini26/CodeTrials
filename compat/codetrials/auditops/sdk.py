"""Tiny local Python SDK for AuditOps v4.6."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from codetrials.auditops.surfaces import (
    build_auditops_demo_summary,
    build_commercial_offers,
    frontend_routes,
)


class AuditOpsClient:
    """Local source-free SDK facade; no network calls."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root

    def summary(self) -> dict[str, object]:
        return build_auditops_demo_summary(self.repo_root)

    def area(self, name: str) -> dict[str, object]:
        areas = cast("dict[str, object]", self.summary()["areas"])
        if name not in areas:
            raise KeyError(f"unknown AuditOps area: {name}")
        value = areas[name]
        return cast("dict[str, object]", value) if isinstance(value, dict) else {"value": value}

    def commercial_offers(self) -> list[dict[str, object]]:
        return [offer.to_public_dict() for offer in build_commercial_offers()]

    def frontend_routes(self) -> list[dict[str, str]]:
        return frontend_routes()


__all__ = ["AuditOpsClient"]
