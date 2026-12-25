"""Local Python SDK facade for v4.7 underwriting."""

from __future__ import annotations

from pathlib import Path

from codetrials.underwriting.commercial import (
    build_underwriting_commercial_offers,
    recommended_underwriting_pilot,
    underwriting_frontend_routes,
)
from codetrials.underwriting.conformance import run_underwriting_conformance
from codetrials.underwriting.readiness import (
    overall_status,
    underwriting_readiness,
    underwriting_readiness_summary,
)
from codetrials.underwriting.verifier import verify_underwriting_artifact


class UnderwritingClient:
    """Local source-free SDK facade; no network calls."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root

    def readiness(self) -> dict[str, object]:
        checks = underwriting_readiness(self.repo_root)
        return {
            "status": overall_status(self.repo_root, checks),
            "summary": underwriting_readiness_summary(checks),
            "checks": [check.to_public_dict() for check in checks],
            "privacy": "source-free Underwriting SDK readiness result",
        }

    def conformance(self, target: str = "all") -> dict[str, object]:
        return run_underwriting_conformance(target).to_public_dict()

    def commercial_offers(self) -> list[dict[str, object]]:
        return [offer.to_public_dict() for offer in build_underwriting_commercial_offers()]

    def recommended_pilot(self) -> dict[str, object]:
        return recommended_underwriting_pilot()

    def frontend_routes(self) -> list[dict[str, object]]:
        return [route.to_public_dict() for route in underwriting_frontend_routes()]

    def verify(self, artifact: Path) -> dict[str, object]:
        return verify_underwriting_artifact(artifact).to_public_dict()


__all__ = ["UnderwritingClient"]
