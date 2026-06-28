"""CodeTrials Context Firewall SDK (Python).

Let agent runtimes and tool gateways integrate zero-trust context decisions: submit
context units, classify context, evaluate an action, fetch the influence report and
provenance graph, list/attest/verify tools, and verify a context proof.

    from codetrials_context import ContextFirewallClient

    client = ContextFirewallClient(base_url="http://localhost:8910")
    client.submit_context_unit(session_id="s1", context_class="repo_docs", content="...")
    result = client.evaluate_action(session_id="s1", mode="enforce")
    if result["decision"] == "block":
        ...

Classification and proof verification reuse the local ``codetrials`` package when it
is importable; otherwise they raise ``ContextSDKError``.
"""

from __future__ import annotations

import json
import urllib.request
from typing import cast


class ContextSDKError(RuntimeError):
    pass


class ContextFirewallClient:
    def __init__(self, base_url: str, token: str | None = None) -> None:
        self.base_url = base_url
        self.token = token

    def _url(self, path: str) -> str:
        return f"{self.base_url.rstrip('/')}{path}"

    def _get(self, path: str) -> object:
        request = urllib.request.Request(self._url(path), method="GET")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    def _post(self, path: str, payload: dict[str, object]) -> object:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(self._url(path), data=data, method="POST")
        request.add_header("Content-Type", "application/json")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(request) as response:
            return json.loads(response.read().decode("utf-8"))

    # --- HTTP operations ------------------------------------------------------

    def submit_context_unit(
        self, *, session_id: str, context_class: str, content: str,
    ) -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            "/api/context-firewall/v1/context",
            {"session_id": session_id, "context_class": context_class, "content": content},
        ))

    def evaluate_action(self, *, session_id: str, mode: str = "enforce") -> dict[str, object]:
        return cast("dict[str, object]", self._post(
            "/api/context-firewall/v1/evaluate-action",
            {"session_id": session_id, "mode": mode},
        ))

    def get_context_graph(self, session_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/context-firewall/v1/graph/{session_id}"))

    def get_influence_report(self, action_id: str) -> dict[str, object]:
        return cast("dict[str, object]", self._get(
            f"/api/context-firewall/v1/influence/{action_id}"))

    def list_tools(self) -> list[dict[str, object]]:
        return cast("list[dict[str, object]]", self._get("/api/context-firewall/v1/tools"))

    # --- Local operations (reuse codetrials when present) ---------------------

    def classify_context(self, content: str, *, context_class: str) -> dict[str, object]:
        try:
            from codetrials.context_firewall.classifier import classify_content
        except ImportError:  # pragma: no cover - external consumers without codetrials
            raise ContextSDKError("codetrials is required for local classification") from None
        return classify_content(content, context_class=context_class).to_dict()

    def verify_context_proof(self, proof: dict[str, object]) -> bool:
        try:
            from codetrials.context_firewall.proof import ContextProof, verify_context_proof
        except ImportError:  # pragma: no cover
            raise ContextSDKError("codetrials is required for proof verification") from None
        record = ContextProof(
            proof_version=str(proof["proof_version"]), proof_id=str(proof["proof_id"]),
            created_at=str(proof["created_at"]),
            codetrials_version=str(proof["codetrials_version"]),
            runtime_session_id=str(proof["runtime_session_id"]),
            intent_hash=str(proof["intent_hash"]), policy_hash=str(proof["policy_hash"]),
            context_graph_hash=str(proof["context_graph_hash"]),
            influence_report_hash=str(proof["influence_report_hash"]),
            tool_policy_hash=str(proof["tool_policy_hash"]), decision=str(proof["decision"]),
            reason_codes=tuple(cast("list[str]", proof.get("reason_codes", []))),
            matched_rules=tuple(cast("list[str]", proof.get("matched_rules", []))),
            evidence_hashes=cast("dict[str, str]", proof.get("evidence_hashes", {})),
            signature=str(proof.get("signature", "")),
        )
        return verify_context_proof(record)

    def attest_tool(
        self, tool: dict[str, object], *, issuer: str = "local-dev",
    ) -> dict[str, object]:
        try:
            from codetrials.context_firewall.tool_attestation import (
                attestation_to_dict_safe,
            )
        except ImportError:  # pragma: no cover
            raise ContextSDKError("codetrials is required for tool attestation") from None
        return attestation_to_dict_safe(tool, issuer=issuer)

    def verify_tool(self, attestation: dict[str, object]) -> bool:
        try:
            from codetrials.context_firewall.tool_attestation import verify_attestation_dict
        except ImportError:  # pragma: no cover
            raise ContextSDKError("codetrials is required for tool verification") from None
        return verify_attestation_dict(attestation)


__all__ = ["ContextFirewallClient", "ContextSDKError"]
