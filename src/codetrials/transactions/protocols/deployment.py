"""Deployment preview adapter with environment preconditions."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class DeploymentPreview(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    environment_hash: str
    expected_version_hash: str
    current_version_hash: str
    precondition_passed: bool
    mutation_applied: bool = False
    preview_hash: str


def preview_deployment(
    environment_hash: str, expected_version_hash: str, current_version_hash: str
) -> DeploymentPreview:
    values = {
        "environment_hash": environment_hash,
        "expected_version_hash": expected_version_hash,
        "current_version_hash": current_version_hash,
    }
    return DeploymentPreview(
        environment_hash=environment_hash,
        expected_version_hash=expected_version_hash,
        current_version_hash=current_version_hash,
        precondition_passed=expected_version_hash == current_version_hash,
        preview_hash=hash_obj(values),
    )
