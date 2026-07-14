"""CodeTrials Agentic Exposure Management SDK (Python).

Reads or builds source-free exposure artifacts through either local helpers (``repo_root``) or the
``/api/exposure/v1/*`` API (``base_url``). Responses carry hashes, buckets, categories, reason
codes, and signatures only — never source, graph internals, names, URLs, repo names, paths, secrets,
tokens, or real cloud/IAM identifiers. No operation scans real clouds/networks or changes systems.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class ExposureSDKError(RuntimeError):
    """Raised when an exposure SDK operation cannot complete safely."""


class ExposureClient:
    """Thin client for CodeTrials Agentic Exposure Management."""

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
            raise ExposureSDKError("base_url is required for remote exposure API calls")
        return f"{self.base_url}{path}"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(self, path: str, method: str) -> dict[str, object]:
        data = b"{}" if method == "POST" else None
        request = urllib.request.Request(self._url(path), data=data, method=method)
        for key, value in self._headers().items():
            request.add_header(key, value)
        with urllib.request.urlopen(request) as response:
            payload: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ExposureSDKError(f"{method} {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise ExposureSDKError("repo_root is required for local exposure SDK operations")
        return self.repo_root

    def _local(self, name: str) -> dict[str, object] | None:
        from codetrials.exposure.store import load_latest

        payload = load_latest(self._root(), name)
        return cast("dict[str, object]", payload) if isinstance(payload, dict) else None

    def build_graph(self) -> dict[str, object]:
        """Build the source-free exposure graph from available artifacts."""
        if self.base_url:
            return self._request("/api/exposure/v1/graph/build", "POST")
        from codetrials.exposure.graph import build_from_repo
        from codetrials.exposure.store import save_latest

        graph = build_from_repo(self._root())
        save_latest(self._root(), "exposure-graph.json", graph)
        return graph

    def enumerate_paths(self) -> dict[str, object]:
        """Enumerate source-free exposure paths through the stored graph."""
        if self.base_url:
            return self._request("/api/exposure/v1/paths/enumerate", "POST")
        from codetrials.exposure.paths import enumerate_paths
        from codetrials.exposure.store import save_latest

        result = enumerate_paths(self._local("exposure-graph.json"))
        save_latest(self._root(), "exposure-paths.json", result)
        return result

    def simulate_blast_radius(self, scenario: str = "compromised-agent") -> dict[str, object]:
        """Run a safe, deterministic blast-radius simulation."""
        if self.base_url:
            return self._request(
                f"/api/exposure/v1/blast-radius/simulate?scenario={scenario}", "POST")
        from codetrials.exposure.simulate import simulate
        from codetrials.exposure.store import save_latest

        result = simulate(scenario, self._local("exposure-graph.json"))
        save_latest(self._root(), "blast-radius-simulation.json", result)
        return result

    def find_chokepoints(self) -> dict[str, object]:
        """Find source-free control choke points over the enumerated paths."""
        if self.base_url:
            return self._request("/api/exposure/v1/chokepoints/find", "POST")
        from codetrials.exposure.chokepoints import find_chokepoints
        from codetrials.exposure.store import save_latest

        result = find_chokepoints(self._local("exposure-paths.json"))
        save_latest(self._root(), "control-chokepoints.json", result)
        return result

    def run_policy_simulation(self) -> dict[str, object]:
        """Run a counterfactual policy simulation using the default template policy."""
        if self.base_url:
            return self._request("/api/exposure/v1/policy-simulator/run", "POST")
        from codetrials.exposure.policy_sim import (
            default_template,
            parse_policy,
            run_policy_simulation,
        )
        from codetrials.exposure.store import save_latest

        result = run_policy_simulation(
            parse_policy(default_template()), self._local("exposure-graph.json"))
        save_latest(self._root(), "counterfactual-policy-result.json", result)
        return result

    def build_scorecard(self) -> dict[str, object]:
        """Build the source-free exposure scorecard."""
        if self.base_url:
            return self._request("/api/exposure/v1/scorecard/build", "POST")
        from codetrials.exposure.scorecard import build_scorecard
        from codetrials.exposure.store import save_latest

        scorecard = build_scorecard(
            self._local("exposure-graph.json"), paths=self._local("exposure-paths.json"),
            blast_radius=self._local("blast-radius-simulation.json"))
        save_latest(self._root(), "exposure-scorecard.json", scorecard)
        return scorecard

    def plan_remediation(self) -> dict[str, object]:
        """Build a dry-run, confirm-gated remediation plan."""
        if self.base_url:
            return self._request("/api/exposure/v1/remediation/plan", "POST")
        from codetrials.exposure.remediation import build_plan
        from codetrials.exposure.store import save_latest

        plan = build_plan(
            self._local("control-chokepoints.json"), self._local("exposure-scorecard.json"),
            self._local("blast-radius-simulation.json"))
        save_latest(self._root(), "exposure-remediation-plan.json", plan)
        return plan

    def build_evidence_bundle(self) -> dict[str, object]:
        """Assemble the source-free exposure evidence bundle."""
        if self.base_url:
            raise ExposureSDKError("build_evidence_bundle is a local operation")
        from codetrials.exposure.evidence import (
            OPTIONAL_ARTIFACTS,
            REQUIRED_ARTIFACTS,
            build_bundle,
        )
        from codetrials.exposure.store import save_latest

        artifacts: dict[str, object] = {}
        for name in (*REQUIRED_ARTIFACTS, *OPTIONAL_ARTIFACTS):
            payload = self._local(name)
            if payload is not None:
                artifacts[name] = payload
        bundle = build_bundle(artifacts)
        save_latest(self._root(), "exposure-evidence-bundle.json", bundle)
        return bundle

    def generate_proof(self) -> dict[str, object]:
        """Build a signed exposure proof over the evidence bundle and scorecard."""
        if self.base_url:
            raise ExposureSDKError("generate_proof is a local operation")
        from codetrials.exposure.proof import build_proof
        from codetrials.exposure.store import save_latest

        proof = build_proof(
            self._local("exposure-evidence-bundle.json"), self._local("exposure-scorecard.json"))
        save_latest(self._root(), "agentic-exposure-proof.json", proof)
        return proof

    def verify_proof(self) -> dict[str, object]:
        """Verify the latest signed exposure proof."""
        if self.base_url:
            return self._request("/api/exposure/v1/proof/verify", "POST")
        from codetrials.exposure.proof import explain_proof, verify_proof

        proof = self._local("agentic-exposure-proof.json") or {}
        return {
            "verified": verify_proof(proof),
            "verification": explain_proof(proof),
            "label": "local_demo",
        }

    def generate_report(self) -> dict[str, object]:
        """Build a source-free exposure report."""
        if self.base_url:
            return self._request("/api/exposure/v1/report", "GET")
        from codetrials.exposure.reports import build_report_from_store

        return build_report_from_store(self._root())


__all__ = ["ExposureClient", "ExposureSDKError"]
