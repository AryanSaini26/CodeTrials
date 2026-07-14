"""CodeTrials Agent Identity & Authorization Fabric SDK (Python).

The identity SDK reads or builds source-free agent authorization artifacts through either local
helpers (``repo_root``) or the ``/api/identity/v1/*`` API (``base_url``). Responses contain hashes,
buckets, categories, recommendation and decision states, proof status, artifact names, and reason
codes only — never raw identities, tool names, scopes text, source, prompts, logs, or secrets. No
operation grants or revokes real access.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class IdentitySDKError(RuntimeError):
    """Raised when an identity SDK operation cannot complete safely."""


class IdentityClient:
    """Thin client for the CodeTrials Agent Identity & Authorization Fabric."""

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
            raise IdentitySDKError("base_url is required for remote identity API calls")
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
            raise IdentitySDKError(f"GET {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _post(self, path: str) -> dict[str, object]:
        request = urllib.request.Request(self._url(path), data=b"{}", method="POST")
        for key, value in self._headers().items():
            request.add_header(key, value)
        with urllib.request.urlopen(request) as response:
            payload: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise IdentitySDKError(f"POST {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise IdentitySDKError("repo_root is required for local identity SDK operations")
        return self.repo_root

    def get_health(self) -> dict[str, object]:
        """Return source-free identity workspace health."""
        if self.base_url:
            return self._get("/api/identity/v1/health")
        from codetrials.identity import store
        from codetrials.identity.common import hash_obj

        doctor = store.doctor(self._root())
        return {
            "schema_version": "1.0",
            "state": doctor["state"],
            "artifact": "identity_health",
            "artifact_hash": hash_obj(doctor),
            "doctor": doctor,
            "status": store.status_summary(self._root()),
            "label": "local_demo",
            "privacy": "source-free identity SDK health response",
        }

    def get_report(self) -> dict[str, object]:
        """Build a source-free identity authorization report."""
        if self.base_url:
            return self._get("/api/identity/v1/report")
        from codetrials.identity.common import hash_obj
        from codetrials.identity.reports import build_report_from_store

        report = build_report_from_store(self._root())
        return {
            "schema_version": "1.0",
            "state": "identity_report_ready",
            "artifact": "identity_report",
            "artifact_hash": hash_obj(report),
            "report": report,
            "label": "local_demo",
            "privacy": "source-free identity SDK report response",
        }

    def get_latest(self, artifact_name: str) -> dict[str, object]:
        """Return an allowlisted source-free latest artifact."""
        if self.base_url:
            return self._get(f"/api/identity/v1/latest/{artifact_name}")
        from codetrials.identity import store
        from codetrials.identity.common import find_forbidden_keys, hash_obj

        if artifact_name not in store.LATEST_FILES:
            raise IdentitySDKError(f"{artifact_name} is not an identity latest artifact")
        value: object = store.load_latest(self._root(), artifact_name)
        if value is None:
            raise IdentitySDKError(f"{artifact_name} does not exist in identity latest storage")
        if isinstance(value, dict) and find_forbidden_keys(cast("dict[str, object]", value)):
            raise IdentitySDKError(f"{artifact_name} failed the source-free privacy check")
        return {
            "schema_version": "1.0",
            "state": "identity_latest_artifact_ready",
            "artifact": "identity_latest_artifact",
            "artifact_hash": hash_obj(cast("object", value)),
            "artifact_name": artifact_name,
            "value": value,
            "label": "local_demo",
            "privacy": "source-free identity SDK latest artifact response",
        }

    def build_feed(self, target: str) -> dict[str, object]:
        """Build and persist a source-free downstream identity feed."""
        if self.base_url:
            return self._post(f"/api/identity/v1/feeds/{target}")
        from codetrials.identity.common import hash_obj
        from codetrials.identity.feeds import build_feed, feed_filename
        from codetrials.identity.reasons import FEED_TARGETS
        from codetrials.identity.store import load_latest, save_latest

        if target not in FEED_TARGETS:
            raise IdentitySDKError(f"unknown identity feed target: {target}")

        def _dict(name: str) -> dict[str, object] | None:
            payload = load_latest(self._root(), name)
            return cast("dict[str, object]", payload) if isinstance(payload, dict) else None

        feed = build_feed(
            target,
            policy=_dict("identity-policy-decision.json"),
            scope=_dict("scope-risk.json"),
            temporal=_dict("temporal-validity.json"),
            proof=_dict("identity-authorization-proof.json"),
            envelope=_dict("authorization-envelope.json"))
        save_latest(self._root(), feed_filename(str(feed["feed_target"])), feed)
        return {
            "schema_version": "1.0",
            "state": "identity_feed_ready",
            "artifact": "identity_feed",
            "artifact_hash": hash_obj(feed),
            "target": target,
            "feed": feed,
            "label": "local_demo",
            "privacy": "source-free identity SDK feed response",
        }

    def verify_proof(self) -> dict[str, object]:
        """Verify the latest identity authorization proof."""
        if self.base_url:
            return self._get("/api/identity/v1/proof/verify")
        from codetrials.identity.common import hash_obj
        from codetrials.identity.proof import explain_proof, verify_proof
        from codetrials.identity.store import load_latest

        proof_payload = load_latest(self._root(), "identity-authorization-proof.json")
        proof = cast("dict[str, object]", proof_payload) if isinstance(proof_payload, dict) else {}
        verified = verify_proof(proof)
        verification = explain_proof(proof)
        return {
            "schema_version": "1.0",
            "state": "identity_proof_verified" if verified else "identity_proof_unverified",
            "artifact": "identity_proof_verification",
            "artifact_hash": hash_obj(verification),
            "verification": verification,
            "verified": verified,
            "label": "local_demo",
            "privacy": "source-free identity SDK proof verification response",
        }


__all__ = ["IdentityClient", "IdentitySDKError"]
