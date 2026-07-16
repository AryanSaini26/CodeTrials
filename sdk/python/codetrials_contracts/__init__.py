"""CodeTrials Assurance Contracts SDK (Python).

Creates/compiles/runs contracts and reads results, trend, exceptions, remediation, proof, and
renewal through either local helpers (``repo_root``) or the ``/api/contracts/v1/*`` API
(``base_url``). Responses carry hashes, buckets, categories, reason codes, and signatures only —
never source, names, URLs, or secrets. No operation makes a live call or changes a customer system.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class ContractSDKError(RuntimeError):
    """Raised when a Contracts SDK operation cannot complete safely."""


class ContractClient:
    """Thin client for the CodeTrials Assurance Contracts."""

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
            raise ContractSDKError("base_url is required for remote Contracts API calls")
        return f"{self.base_url}{path}"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(self, path: str, method: str, body: object | None = None) -> dict[str, object]:
        data = json.dumps(body if body is not None else {}).encode("utf-8") if (
            method == "POST") else None
        request = urllib.request.Request(self._url(path), data=data, method=method)
        for key, value in self._headers().items():
            request.add_header(key, value)
        with urllib.request.urlopen(request) as response:
            payload: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ContractSDKError(f"{method} {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise ContractSDKError("repo_root is required for local Contracts operations")
        return self.repo_root

    def _contract(self) -> object:
        from codetrials.contracts import store
        from codetrials.contracts.schema import load_contract

        raw = store.load_latest(self._root(), "contract.yaml")
        return load_contract(raw) if isinstance(raw, str) else {}

    def create_contract(self, profile: str = "continuous-assurance") -> dict[str, object]:
        """Create a proposed contract from a profile."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts", "POST", {"profile": profile})
        from codetrials.contracts import store
        from codetrials.contracts.profiles import build_contract, render_contract_yaml

        contract = build_contract(profile)
        store.save_latest(self._root(), "contract.yaml", render_contract_yaml(contract))
        return contract

    def compile_contract(self) -> dict[str, object]:
        """Compile the latest contract into an evaluation plan."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts/latest/compile", "POST")
        from codetrials.contracts import store
        from codetrials.contracts.compiler import compile_contract

        plan = compile_contract(self._contract())
        store.save_latest(self._root(), "compiled-plan.json", plan)
        return plan

    def run_contract(self) -> dict[str, object]:
        """Run an assurance evaluation."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts/latest/run", "POST")
        from codetrials.contracts.run import run_and_record

        return run_and_record(self._root(), self._contract())

    def get_results(self) -> dict[str, object]:
        """Return the latest assurance results."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts/latest/results", "GET")
        from codetrials.contracts import store

        return store.latest_dict(self._root(), "assurance-results.json") or {}

    def get_trend(self) -> dict[str, object]:
        """Return a source-free trend summary."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts/latest/trend", "GET")
        from codetrials.contracts import store
        from codetrials.contracts.trend import build_trend

        return build_trend(store.load_latest(self._root(), "result-ledger.json") or {})

    def get_exceptions(self) -> dict[str, object]:
        """Return recorded exceptions."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts/latest/exceptions", "GET")
        from codetrials.contracts import store

        return store.latest_dict(self._root(), "exceptions.json") or {"exceptions": []}

    def get_remediation(self) -> dict[str, object]:
        """Return the remediation plan for the latest run."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts/latest/remediation", "GET")
        from codetrials.contracts import store
        from codetrials.contracts.accountability import build_remediation_plan

        return build_remediation_plan(store.latest_dict(self._root(), "assurance-run.json") or {})

    def generate_proof(self) -> dict[str, object]:
        """Build a signed assurance proof."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts/latest/proof", "GET")
        from codetrials.contracts import store
        from codetrials.contracts.proof import build_manifest, build_proof

        manifest = build_manifest(run=store.latest_dict(self._root(), "assurance-run.json") or {})
        proof = build_proof(manifest)
        store.save_latest(self._root(), "contract-proof.json", proof)
        return proof

    def verify_proof(self, proof: dict[str, object] | None = None) -> dict[str, object]:
        """Verify an assurance proof."""
        if self.base_url:
            return self._request("/api/contracts/v1/proofs/verify", "POST", proof)
        from codetrials.contracts import store
        from codetrials.contracts.proof import explain_proof, verify_proof

        target = proof if proof is not None else (
            store.latest_dict(self._root(), "contract-proof.json") or {})
        return {"verified": verify_proof(target), "verification": explain_proof(target)}

    def get_renewal(self) -> dict[str, object]:
        """Evaluate renewal readiness."""
        if self.base_url:
            return self._request("/api/contracts/v1/contracts/latest/renewal", "GET")
        from codetrials.contracts import store
        from codetrials.contracts.renewal import evaluate_renewal

        return evaluate_renewal(
            run=store.latest_dict(self._root(), "assurance-run.json") or {},
            proof=store.latest_dict(self._root(), "contract-proof.json"))


__all__ = ["ContractClient", "ContractSDKError"]
