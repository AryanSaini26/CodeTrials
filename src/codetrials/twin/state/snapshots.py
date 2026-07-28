"""Causal, source-free Operational Twin state snapshots."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.twin.state.environment import EnvironmentState
from codetrials.twin.state.resources import ResourceState
from codetrials.twin.state.variables import StateVariable, value_in_domain


class CausalMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    lamport_counter: int = Field(ge=0)
    parent_snapshot_hashes: tuple[str, ...] = ()
    observed_version_hashes: tuple[str, ...] = ()


class StateSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["5.0"] = "5.0"
    snapshot_id: str = Field(pattern=r"^snapshot-[a-f0-9]{32}$")
    model_id: str = Field(pattern=r"^model-[a-f0-9]{16,64}$")
    source_category: Literal["fixture", "synthetic", "modeled", "observed"]
    captured_at: str
    expires_at: str
    causal: CausalMetadata
    variables: tuple[StateVariable, ...]
    resources: tuple[ResourceState, ...] = ()
    environment: EnvironmentState
    limitations: tuple[str, ...] = ()

    def digest(self) -> str:
        payload = self.model_dump(mode="json")
        return hashlib.sha256(
            json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest()


class SnapshotDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model_id: str = Field(pattern=r"^model-[a-f0-9]{16,64}$")
    source_category: Literal["fixture", "synthetic", "modeled", "observed"]
    captured_at: str
    expires_at: str
    causal: CausalMetadata = CausalMetadata(lamport_counter=0)
    variables: tuple[StateVariable, ...]
    resources: tuple[ResourceState, ...] = ()
    environment: EnvironmentState
    limitations: tuple[str, ...] = ()


class SnapshotComparison(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    before_hash: str
    after_hash: str
    changed_variables: tuple[str, ...]
    added_resources: tuple[str, ...]
    removed_resources: tuple[str, ...]
    changed_resources: tuple[str, ...]
    unknown_variables: tuple[str, ...]
    causal_order: Literal["before", "concurrent_or_unrelated", "same"]


def build_snapshot(
    *,
    model_id: str,
    source_category: Literal["fixture", "synthetic", "modeled", "observed"],
    captured_at: str,
    expires_at: str,
    variables: tuple[StateVariable, ...],
    environment: EnvironmentState,
    resources: tuple[ResourceState, ...] = (),
    causal: CausalMetadata | None = None,
    limitations: tuple[str, ...] = (),
) -> StateSnapshot:
    invalid = [item.variable_id for item in variables if not value_in_domain(item)]
    if invalid:
        raise ValueError(f"state values outside declared domains: {','.join(sorted(invalid))}")
    names = [item.variable_id for item in variables]
    if len(names) != len(set(names)):
        raise ValueError("state snapshot contains duplicate variables")
    resource_ids = [item.resource_id for item in resources]
    if len(resource_ids) != len(set(resource_ids)):
        raise ValueError("state snapshot contains duplicate resources")
    seed = {
        "model_id": model_id,
        "source_category": source_category,
        "captured_at": captured_at,
        "expires_at": expires_at,
        "causal": (causal or CausalMetadata(lamport_counter=0)).model_dump(mode="json"),
        "variables": [item.model_dump(mode="json") for item in variables],
        "resources": [item.model_dump(mode="json") for item in resources],
        "environment": environment.model_dump(mode="json"),
        "limitations": list(limitations),
    }
    digest = hashlib.sha256(
        json.dumps(seed, separators=(",", ":"), sort_keys=True).encode()
    ).hexdigest()
    return StateSnapshot(
        snapshot_id=f"snapshot-{digest[:32]}",
        model_id=model_id,
        source_category=source_category,
        captured_at=captured_at,
        expires_at=expires_at,
        causal=causal or CausalMetadata(lamport_counter=0),
        variables=variables,
        resources=resources,
        environment=environment,
        limitations=limitations,
    )


def compare_snapshots(before: StateSnapshot, after: StateSnapshot) -> SnapshotComparison:
    before_variables = {item.variable_id: item for item in before.variables}
    after_variables = {item.variable_id: item for item in after.variables}
    changed_variables = tuple(
        sorted(
            name
            for name in set(before_variables) | set(after_variables)
            if before_variables.get(name) != after_variables.get(name)
        )
    )
    before_resources = {item.resource_id: item for item in before.resources}
    after_resources = {item.resource_id: item for item in after.resources}
    shared = set(before_resources) & set(after_resources)
    if before.digest() == after.digest():
        causal_order: Literal["before", "concurrent_or_unrelated", "same"] = "same"
    elif after.causal.lamport_counter > before.causal.lamport_counter:
        causal_order = "before"
    else:
        causal_order = "concurrent_or_unrelated"
    return SnapshotComparison(
        before_hash=before.digest(),
        after_hash=after.digest(),
        changed_variables=changed_variables,
        added_resources=tuple(sorted(set(after_resources) - set(before_resources))),
        removed_resources=tuple(sorted(set(before_resources) - set(after_resources))),
        changed_resources=tuple(
            sorted(name for name in shared if before_resources[name] != after_resources[name])
        ),
        unknown_variables=tuple(
            sorted(
                item.variable_id
                for item in after.variables
                if item.value.status in {"unknown", "uncertain"}
            )
        ),
        causal_order=causal_order,
    )


def snapshot_is_stale(
    snapshot: StateSnapshot,
    *,
    now: datetime | None = None,
    expected_model_id: str | None = None,
    expected_versions: tuple[str, ...] = (),
) -> bool:
    current = now or datetime.now(UTC)
    expires = datetime.fromisoformat(snapshot.expires_at.replace("Z", "+00:00"))
    if current >= expires:
        return True
    if expected_model_id is not None and snapshot.model_id != expected_model_id:
        return True
    return bool(
        expected_versions
        and set(expected_versions) != set(snapshot.causal.observed_version_hashes)
    )
