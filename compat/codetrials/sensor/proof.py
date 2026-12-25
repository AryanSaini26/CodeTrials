"""Sensor proof package (Phase 17).

Binds every sensor artifact — telemetry schema, privacy policy, per-source events, agent traces,
privacy check, event store, exports, replay result, downstream feeds, and report — into one
HMAC-SHA256 signature over canonical JSON. Verification recomputes the signature; tampering with any
bound artifact invalidates it. Reuses the same signing helpers/key as every other CodeTrials proof.
Public-safe: hashes and a signature only.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from codetrials import __version__
from codetrials.sensor.common import hash_obj, sha, sign_canonical, verify_signature

PROOF_VERSION = "1.0"

REQUIRED_ARTIFACTS: tuple[str, ...] = (
    "agent-telemetry-schema.json", "sensor-privacy-policy.yaml", "agent-traces.jsonl",
    "sensor-event-store.jsonl")


class SensorProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class SensorProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    telemetry_schema_hash: str
    privacy_policy_hash: str
    github_events_hash: str
    mcp_events_hash: str
    ci_events_hash: str
    local_agent_events_hash: str
    agent_traces_hash: str
    privacy_check_hash: str
    event_store_hash: str
    exports_hash: str
    replay_result_hash: str
    gateway_feed_hash: str
    adr_feed_hash: str
    trust_feed_hash: str
    sensor_report_hash: str
    sensor_state: str
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        if not with_signature:
            data.pop("signature", None)
        return data


def _hash(value: object) -> str:
    if value is None:
        return hash_obj(None)
    if isinstance(value, str):
        return sha(value)
    return hash_obj(value)


def build_proof(artifacts: dict[str, object]) -> SensorProof:
    """Build a signed sensor proof from stored artifacts (missing -> empty hashes)."""
    store = artifacts.get("sensor-event-store.jsonl")
    sensor_state = "sensor_ready"
    if isinstance(store, str) and store.strip():
        sensor_state = "sensor_event_store_valid"

    seed = _hash(artifacts.get("agent-traces.jsonl")) + _hash(
        artifacts.get("sensor-event-store.jsonl"))
    proof = SensorProof(
        proof_version=PROOF_VERSION,
        proof_id=f"ctsensorpf_{sha(seed)[:12]}",
        created_at=datetime.now(UTC).isoformat(),
        codetrials_version=__version__,
        telemetry_schema_hash=_hash(artifacts.get("agent-telemetry-schema.json")),
        privacy_policy_hash=_hash(artifacts.get("sensor-privacy-policy.yaml")),
        github_events_hash=_hash(artifacts.get("github-events.json")),
        mcp_events_hash=_hash(artifacts.get("mcp-events.json")),
        ci_events_hash=_hash(artifacts.get("ci-events.json")),
        local_agent_events_hash=_hash(artifacts.get("local-agent-events.json")),
        agent_traces_hash=_hash(artifacts.get("agent-traces.jsonl")),
        privacy_check_hash=_hash(artifacts.get("privacy-check.json")),
        event_store_hash=_hash(artifacts.get("sensor-event-store.jsonl")),
        exports_hash=_hash(artifacts.get("otel-export.json")),
        replay_result_hash=_hash(artifacts.get("replay-result.json")),
        gateway_feed_hash=_hash(artifacts.get("gateway-sensor-feed.json")),
        adr_feed_hash=_hash(artifacts.get("adr-sensor-feed.json")),
        trust_feed_hash=_hash(artifacts.get("trust-sensor-feed.json")),
        sensor_report_hash=_hash(artifacts.get("sensor-report.html")),
        sensor_state=sensor_state,
    )
    return replace(proof, signature=sign_canonical(proof.to_dict(with_signature=False)))


def verify_proof(proof: SensorProof) -> bool:
    if not proof.signature:
        return False
    return verify_signature(proof.to_dict(with_signature=False), proof.signature)


def proof_from_dict(raw: dict[str, object]) -> SensorProof:
    def g(key: str) -> str:
        return str(raw.get(key, ""))

    return SensorProof(
        proof_version=str(raw.get("proof_version", PROOF_VERSION)),
        proof_id=g("proof_id"),
        created_at=g("created_at"),
        codetrials_version=g("codetrials_version"),
        telemetry_schema_hash=g("telemetry_schema_hash"),
        privacy_policy_hash=g("privacy_policy_hash"),
        github_events_hash=g("github_events_hash"),
        mcp_events_hash=g("mcp_events_hash"),
        ci_events_hash=g("ci_events_hash"),
        local_agent_events_hash=g("local_agent_events_hash"),
        agent_traces_hash=g("agent_traces_hash"),
        privacy_check_hash=g("privacy_check_hash"),
        event_store_hash=g("event_store_hash"),
        exports_hash=g("exports_hash"),
        replay_result_hash=g("replay_result_hash"),
        gateway_feed_hash=g("gateway_feed_hash"),
        adr_feed_hash=g("adr_feed_hash"),
        trust_feed_hash=g("trust_feed_hash"),
        sensor_report_hash=g("sensor_report_hash"),
        sensor_state=g("sensor_state"),
        signature=g("signature"),
    )


def missing_required(artifacts: dict[str, object]) -> list[str]:
    return [name for name in REQUIRED_ARTIFACTS if artifacts.get(name) is None]


def bundle_proof(proof: SensorProof, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("sensor-proof.json", json.dumps(proof.to_dict(), indent=2))
    return out_path


def explain_proof(proof: SensorProof) -> str:
    valid = "valid" if verify_proof(proof) else "INVALID"
    return (
        f"Sensor proof {proof.proof_id} (v{proof.proof_version}): "
        f"state {proof.sensor_state}, signature {valid}. "
        "Binds telemetry schema, privacy policy, per-source events, agent traces, privacy check, "
        "event store, exports, replay result, Gateway/ADR/Trust feeds, and report."
    )


def load_artifacts(repo_root: Path) -> dict[str, object]:
    """Load the latest sensor artifacts for proof generation."""
    from codetrials.sensor.store import load_latest

    names = (
        "agent-telemetry-schema.json", "sensor-privacy-policy.yaml", "github-events.json",
        "mcp-events.json", "ci-events.json", "local-agent-events.json", "agent-traces.jsonl",
        "privacy-check.json", "sensor-event-store.jsonl", "otel-export.json", "replay-result.json",
        "gateway-sensor-feed.json", "adr-sensor-feed.json", "trust-sensor-feed.json",
        "sensor-report.html")
    artifacts: dict[str, object] = {}
    for name in names:
        value = load_latest(repo_root, name)
        if value is not None:
            artifacts[name] = value
    return artifacts
