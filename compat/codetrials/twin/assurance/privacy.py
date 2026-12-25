"""Comprehensive source-free privacy audit for Twin artifacts."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.twin.privacy import assert_public_artifact


class PrivacyAudit(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: str
    artifacts_checked: int
    violating_indices: tuple[int, ...]
    source_free: bool


def audit_twin_artifacts(artifacts: tuple[object, ...]) -> PrivacyAudit:
    violations: list[int] = []
    for index, artifact in enumerate(artifacts):
        try:
            assert_public_artifact(artifact, source=f"twin-artifact-{index}")
        except ValueError:
            violations.append(index)
    return PrivacyAudit(
        status="failed" if violations else "passed",
        artifacts_checked=len(artifacts),
        violating_indices=tuple(violations),
        source_free=not violations,
    )
