"""Signed context proof: independently verifiable explanation of a decision.

A context proof binds the hashes of the intent, policy, context graph, influence
report, and tool policy to the final decision and its reason codes, signed with
HMAC-SHA256. Verification recomputes the signature, so tampering with any hash, the
decision, or a reason code is detected. The proof contains only hashes, categories,
and reason codes — never raw context.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials import __version__
from codetrials.context_firewall.gate import evaluate_session, session_decision
from codetrials.context_firewall.graph import build_graph, graph_hash
from codetrials.context_firewall.influence import analyze_influence, influence_report_hash

_KEY_ENV = "CODETRIALS_CONTEXT_KEY"
_DEFAULT_KEY = "codetrials-local-context-key"
PROOF_VERSION = "1.0"


class ContextProofError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ContextProof:
    proof_version: str
    proof_id: str
    created_at: str
    codetrials_version: str
    runtime_session_id: str
    intent_hash: str
    policy_hash: str
    context_graph_hash: str
    influence_report_hash: str
    tool_policy_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    matched_rules: tuple[str, ...]
    evidence_hashes: dict[str, str]
    signature: str = ""

    def to_dict(self, *, with_signature: bool = True) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        data["matched_rules"] = list(self.matched_rules)
        if not with_signature:
            data.pop("signature", None)
        return data


def _key() -> str:
    return os.environ.get(_KEY_ENV) or _DEFAULT_KEY


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sign(proof: ContextProof) -> str:
    canonical = json.dumps(proof.to_dict(with_signature=False), sort_keys=True,
                           separators=(",", ":"))
    return hmac.new(_key().encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def build_context_proof(repo_root: Path, session_id: str) -> ContextProof:
    """Build a signed context proof for a runtime session's decision."""
    from codetrials.context_firewall.tool_policy import compile_tool_policy, tool_policy_to_yaml
    from codetrials.db import RunRepository

    graph = build_graph(repo_root, session_id)
    report = analyze_influence(graph)
    decisions = evaluate_session(repo_root, session_id, mode="enforce")
    decision = session_decision(decisions)
    reason_codes = tuple(sorted({rc for d in decisions for rc in d.reason_codes}))

    session = RunRepository(repo_root).get_runtime_session(session_id)
    intent_hash = _sha(session.raw_intent) if session is not None else _sha("")
    policy_yaml = tool_policy_to_yaml(compile_tool_policy(repo_root))
    policy_hash = _sha(policy_yaml)

    proof = ContextProof(
        proof_version=PROOF_VERSION, proof_id=f"proof_{session_id}",
        created_at=datetime.now(UTC).isoformat(), codetrials_version=__version__,
        runtime_session_id=session_id, intent_hash=intent_hash, policy_hash=policy_hash,
        context_graph_hash=graph_hash(graph), influence_report_hash=influence_report_hash(report),
        tool_policy_hash=policy_hash, decision=decision, reason_codes=reason_codes,
        matched_rules=reason_codes,
        evidence_hashes={"graph": graph_hash(graph),
                         "influence": influence_report_hash(report)},
    )
    return replace(proof, signature=_sign(proof))


def verify_context_proof(proof: ContextProof) -> bool:
    if not proof.signature:
        return False
    return hmac.compare_digest(_sign(proof), proof.signature)


def context_proof_to_json(proof: ContextProof) -> str:
    return json.dumps(proof.to_dict(), indent=2) + "\n"


def load_context_proof(path: Path) -> ContextProof:
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    try:
        return ContextProof(
            proof_version=str(raw["proof_version"]), proof_id=str(raw["proof_id"]),
            created_at=str(raw["created_at"]), codetrials_version=str(raw["codetrials_version"]),
            runtime_session_id=str(raw["runtime_session_id"]), intent_hash=str(raw["intent_hash"]),
            policy_hash=str(raw["policy_hash"]),
            context_graph_hash=str(raw["context_graph_hash"]),
            influence_report_hash=str(raw["influence_report_hash"]),
            tool_policy_hash=str(raw["tool_policy_hash"]), decision=str(raw["decision"]),
            reason_codes=tuple(cast("list[str]", raw.get("reason_codes", []))),
            matched_rules=tuple(cast("list[str]", raw.get("matched_rules", []))),
            evidence_hashes=cast("dict[str, str]", raw.get("evidence_hashes", {})),
            signature=str(raw.get("signature", "")),
        )
    except KeyError as error:
        raise ContextProofError(f"malformed proof: missing {error}") from error


def save_context_proof(repo_root: Path, proof: ContextProof) -> Path:
    from codetrials.context_firewall.store import context_dir

    path = context_dir(repo_root) / "proofs" / f"{proof.runtime_session_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(context_proof_to_json(proof), encoding="utf-8")
    return path


def explain_context_proof(proof: ContextProof) -> str:
    status = "verified" if verify_context_proof(proof) else "INVALID"
    lines = [
        f"# Context proof {proof.proof_id} ({status})",
        "",
        f"Session: {proof.runtime_session_id}",
        f"Decision: {proof.decision}",
        f"Reason codes: {', '.join(proof.reason_codes) or 'none'}",
        "",
        "## Bound hashes",
        f"- intent: {proof.intent_hash[:16]}",
        f"- policy: {proof.policy_hash[:16]}",
        f"- context graph: {proof.context_graph_hash[:16]}",
        f"- influence report: {proof.influence_report_hash[:16]}",
        "",
        "_This proof binds the decision to the context graph and influence report; "
        "any tampering breaks the signature._",
    ]
    return "\n".join(lines) + "\n"
