"""CI participant fixture with run-id reconciliation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class CiRun(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    commit_hash: str
    status: str
    evidence_hash: str


def fixture_ci_run(commit_hash: str, status: str = "passed") -> CiRun:
    values = {"commit_hash": commit_hash, "status": status}
    return CiRun(
        run_id="ci-" + hash_obj(values)[:20],
        commit_hash=commit_hash,
        status=status,
        evidence_hash=hash_obj(values),
    )

