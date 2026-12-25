"""GitHub transaction fixture/dry-run adapter."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj

GithubOperation = Literal[
    "create_branch",
    "create_pr",
    "update_pr",
    "create_check",
    "merge_preview",
    "revert_preview",
]


class GithubDryRunResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    operation: GithubOperation
    applied: Literal[False] = False
    base_sha: str
    expected_sha: str
    precondition_passed: bool
    request_digest: str
    evidence_origin: str = "fixture_dry_run"


def preview_github_operation(
    operation: GithubOperation,
    *,
    base_sha: str,
    expected_sha: str,
    arguments: dict[str, object],
) -> GithubDryRunResult:
    return GithubDryRunResult(
        operation=operation,
        base_sha=base_sha,
        expected_sha=expected_sha,
        precondition_passed=base_sha == expected_sha,
        request_digest=hash_obj({"operation": operation, "arguments": arguments}),
    )

