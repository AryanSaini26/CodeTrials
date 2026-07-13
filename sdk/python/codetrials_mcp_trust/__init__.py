"""CodeTrials MCP Trust Fabric SDK (Python).

The MCP Trust SDK reads or builds source-free MCP posture artifacts through
either local helpers (``repo_root``) or the ``/api/mcp-trust/v1/*`` API
(``base_url``). Responses contain hashes, buckets, categories, proof status,
artifact names, and reason codes only — never raw MCP descriptors, URLs, source,
prompts, logs, identities, customer data, or secrets.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import Any, cast


class McpTrustSDKError(RuntimeError):
    """Raised when an MCP Trust SDK operation cannot complete safely."""


class McpTrustClient:
    """Thin client for the CodeTrials MCP Trust Fabric."""

    def __init__(
        self,
        *,
        repo_root: str | Path | None = None,
        base_url: str | None = None,
        token: str | None = None,
    ) -> None:
        if repo_root is None and base_url is None:
            repo_root = "."
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else None
        self.base_url = base_url.rstrip("/") if base_url else None
        self.token = token

    def _url(self, path: str) -> str:
        if self.base_url is None:
            raise McpTrustSDKError("base_url is required for remote MCP Trust API calls")
        return f"{self.base_url}{path}"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _get(self, path: str) -> dict[str, object]:
        request = urllib.request.Request(self._url(path), method="GET")
        for key, value in self._headers().items():
            request.add_header(key, value)
        with urllib.request.urlopen(request) as response:
            payload: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise McpTrustSDKError(f"GET {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _post(self, path: str) -> dict[str, object]:
        request = urllib.request.Request(self._url(path), data=b"{}", method="POST")
        for key, value in self._headers().items():
            request.add_header(key, value)
        with urllib.request.urlopen(request) as response:
            payload: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise McpTrustSDKError(f"POST {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise McpTrustSDKError("repo_root is required for local MCP Trust SDK operations")
        return self.repo_root

    def get_health(self) -> dict[str, object]:
        """Return source-free MCP Trust workspace health."""

        if self.base_url:
            return self._get("/api/mcp-trust/v1/health")
        from codetrials.change.common import hash_obj
        from codetrials.mcp_trust import store

        doctor = store.doctor(self._root())
        payload: dict[str, object] = {
            "schema_version": "3.5",
            "state": doctor["state"],
            "artifact": "mcp_trust_health",
            "artifact_hash": hash_obj(doctor),
            "doctor": doctor,
            "status": store.status_summary(self._root()),
            "label": "pilot_candidate",
            "privacy": "source-free MCP Trust SDK health response",
        }
        return payload

    def get_report(self) -> dict[str, object]:
        """Build a source-free MCP Trust summary report."""

        if self.base_url:
            return self._get("/api/mcp-trust/v1/report")
        from codetrials.change.common import hash_obj
        from codetrials.mcp_trust.report import build_report_model

        report = build_report_model(self._root()).to_public_dict()
        return {
            "schema_version": "3.5",
            "state": "mcp_trust_report_ready",
            "artifact": "mcp_trust_report",
            "artifact_hash": hash_obj(report),
            "report": report,
            "label": "pilot_candidate",
            "privacy": "source-free MCP Trust SDK report response",
        }

    def get_latest(self, artifact_name: str) -> dict[str, object]:
        """Return an allowlisted source-free latest artifact."""

        if self.base_url:
            return self._get(f"/api/mcp-trust/v1/latest/{artifact_name}")
        from codetrials.change.common import hash_obj
        from codetrials.mcp_trust import store
        from codetrials.mcp_trust.privacy import assert_mcp_public_artifact

        if artifact_name not in store.LATEST_FILES:
            raise McpTrustSDKError(f"{artifact_name} is not an MCP Trust latest artifact")
        value = store.load_latest(self._root(), artifact_name)
        if value is None:
            raise McpTrustSDKError(f"{artifact_name} does not exist in MCP Trust latest storage")
        assert_mcp_public_artifact(value, source=artifact_name)
        return {
            "schema_version": "3.5",
            "state": "mcp_trust_latest_artifact_ready",
            "artifact": "mcp_trust_latest_artifact",
            "artifact_hash": hash_obj(value),
            "artifact_name": artifact_name,
            "value": value,
            "label": "pilot_candidate",
            "privacy": "source-free MCP Trust SDK latest artifact response",
        }

    def build_feed(self, target: str) -> dict[str, object]:
        """Build and persist a source-free downstream MCP Trust feed."""

        if self.base_url:
            return self._post(f"/api/mcp-trust/v1/feeds/{target}")
        from codetrials.change.common import hash_obj
        from codetrials.mcp_trust.feed import build_feed
        from codetrials.mcp_trust.store import save_latest

        if target not in {"gateway", "change", "trust", "live", "adr"}:
            raise McpTrustSDKError(f"unknown MCP Trust feed target: {target}")
        feed = build_feed(self._root(), cast("Any", target)).to_public_dict()
        save_latest(self._root(), f"{target}-mcp-feed.json", feed)
        return {
            "schema_version": "3.5",
            "state": "mcp_trust_feed_ready",
            "artifact": "mcp_trust_feed",
            "artifact_hash": hash_obj(feed),
            "target": target,
            "feed": feed,
            "label": "pilot_candidate",
            "privacy": "source-free MCP Trust SDK feed response",
        }

    def verify_proof(self) -> dict[str, object]:
        """Verify the latest MCP Trust proof against current source-free latest artifacts."""

        if self.base_url:
            return self._get("/api/mcp-trust/v1/proof/verify")
        from codetrials.change.common import hash_obj
        from codetrials.mcp_trust.proof import build_proof, explain_proof
        from codetrials.mcp_trust.store import load_latest

        proof_payload = load_latest(self._root(), "mcp-trust-proof.json")
        proof = build_proof(self._root())
        if isinstance(proof_payload, dict):
            from codetrials.mcp_trust.proof import validate_proof_mapping

            proof = validate_proof_mapping(proof_payload)
        verification = explain_proof(proof, repo_root=self._root())
        verified = bool(
            verification.get("signature_verified") and verification.get("latest_artifact_match")
        )
        return {
            "schema_version": "3.5",
            "state": "mcp_trust_proof_verified" if verified else "mcp_trust_proof_unverified",
            "artifact": "mcp_trust_proof_verification",
            "artifact_hash": hash_obj(verification),
            "verification": verification,
            "label": "pilot_candidate",
            "privacy": "source-free MCP Trust SDK proof verification response",
        }
