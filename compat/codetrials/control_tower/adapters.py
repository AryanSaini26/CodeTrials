"""Source-free snapshot source adapters (Phase 5).

Each adapter reads the source-free artifacts an existing CodeTrials system already produces and
projects them into a compact snapshot summary — a status/risk bucket, a proof-status bucket, and an
artifact hash. Adapters never rebuild the source systems and never read raw material. A missing
artifact is an advisory warning (``present: False``), never a failure. All identifiers are re-hashed
so no upstream identifier is copied verbatim into the snapshot.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import cast

from codetrials.control_tower.common import sha
from codetrials.control_tower.reasons import SNAPSHOT_SOURCES

_Summary = dict[str, object]


def _read(repo_root: Path, system: str, name: str) -> object | None:
    path = repo_root / ".codetrials" / system / "latest" / name
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _dict(value: object) -> dict[str, object]:
    return cast("dict[str, object]", value) if isinstance(value, dict) else {}


def _first(value: object, keys: tuple[str, ...], default: str = "unknown") -> str:
    data = _dict(value)
    for key in keys:
        if key in data and data[key] is not None:
            return str(data[key])
    return default


def _normalize_risk(value: str) -> str:
    mapping = {
        "exposure_low": "low", "exposure_medium": "medium", "exposure_high": "high",
        "exposure_critical": "critical", "identity_trusted": "low",
        "identity_requires_approval": "high", "identity_block": "critical",
        "mcp_trusted": "low", "mcp_warn": "medium", "mcp_requires_approval": "high",
        "mcp_block": "critical", "broad": "high", "admin_like": "critical",
        "write_limited": "medium", "read_only": "low",
    }
    if value in ("low", "medium", "high", "critical", "unknown", "none"):
        return "low" if value == "none" else value
    return mapping.get(value, "unknown")


def _proof_bucket(payload: object) -> str:
    status = _first(payload, ("proof_status",), "")
    if status.endswith("proof_valid"):
        return "valid"
    if status.endswith("proof_invalid"):
        return "invalid"
    return "missing" if not status else "unknown"


def _summary(present: bool, bucket: str, hash_seed: str, *, proof: str = "unknown") -> _Summary:
    return {
        "present": present,
        "risk_bucket": bucket if present else "unknown",
        "proof_status_bucket": proof,
        "artifact_hash": sha(hash_seed) if present else "unknown",
    }


def _bucket_adapter(
    system: str, artifact: str, keys: tuple[str, ...], *,
    proof_artifact: str | None = None,
) -> Callable[[Path], _Summary]:
    def _adapter(repo_root: Path) -> _Summary:
        payload = _read(repo_root, system, artifact)
        if payload is None:
            return _summary(False, "unknown", "")
        bucket = _normalize_risk(_first(payload, keys, "unknown"))
        proof = "unknown"
        if proof_artifact is not None:
            proof = _proof_bucket(_read(repo_root, system, proof_artifact))
        seed = f"{system}:{artifact}:{bucket}"
        return _summary(True, bucket, seed, proof=proof)
    return _adapter


adapt_exposure = _bucket_adapter(
    "exposure", "exposure-scorecard.json", ("overall_exposure_bucket",),
    proof_artifact="agentic-exposure-proof.json")
adapt_identity = _bucket_adapter(
    "identity", "identity-policy-decision.json", ("overall_risk_bucket", "decision_state"),
    proof_artifact="identity-authorization-proof.json")
adapt_mcp_trust = _bucket_adapter(
    "mcp_trust", "mcp-policy-decision.json", ("risk_bucket", "policy_decision"),
    proof_artifact="mcp-trust-proof.json")
adapt_change = _bucket_adapter(
    "change", "change-policy-decision.json", ("confidence_bucket", "decision_state"),
    proof_artifact="change-assurance-proof.json")
adapt_live = _bucket_adapter("live", "live-check.json", ("risk_bucket", "conclusion"))
adapt_gateway = _bucket_adapter(
    "gateway", "gateway-decision.json", ("gateway_decision_bucket", "risk_bucket"))
adapt_adr = _bucket_adapter("adr", "adr-detection.json", ("adr_detection_bucket", "risk_bucket"))
adapt_trust = _bucket_adapter("trust", "trust-gaps.json", ("trust_gap_bucket", "risk_bucket"))
adapt_sensor = _bucket_adapter("sensor", "sensor-summary.json", ("risk_bucket",))
adapt_redteam = _bucket_adapter("redteam", "redteam-summary.json", ("risk_bucket",))
adapt_agentops = _bucket_adapter("agentops", "agentops-summary.json", ("risk_bucket",))
adapt_workgraph = _bucket_adapter("workgraph", "workgraph-summary.json", ("risk_bucket",))
adapt_skillchain = _bucket_adapter("skillchain", "skillchain-summary.json", ("risk_bucket",))


ADAPTERS: dict[str, Callable[[Path], _Summary]] = {
    "exposure": adapt_exposure,
    "identity": adapt_identity,
    "mcp_trust": adapt_mcp_trust,
    "change": adapt_change,
    "live": adapt_live,
    "gateway": adapt_gateway,
    "adr": adapt_adr,
    "trust": adapt_trust,
    "sensor": adapt_sensor,
    "redteam": adapt_redteam,
    "agentops": adapt_agentops,
    "workgraph": adapt_workgraph,
    "skillchain": adapt_skillchain,
}


def collect(
    repo_root: object, *, sources: list[str] | None = None,
) -> dict[str, _Summary]:
    """Collect source-free snapshot summaries from the requested source systems."""
    root = repo_root if isinstance(repo_root, Path) else Path(str(repo_root))
    requested = [s for s in (sources or SNAPSHOT_SOURCES) if s in ADAPTERS]
    summaries: dict[str, _Summary] = {}
    for system in requested:
        try:
            summaries[system] = ADAPTERS[system](root)
        except Exception:
            summaries[system] = _summary(False, "unknown", "")
    return summaries
