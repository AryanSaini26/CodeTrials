"""CodeTrials Assessment SDK (Python).

Drives the AI Coding Agent Security Assessment through either local helpers (``repo_root``) or the
``/api/assessment/v1/*`` API (``base_url``). Responses carry hashes, buckets, categories, reason
codes, and signatures only — never source, names, URLs, paths, secrets, or identities. No operation
makes a live external call, opens a ticket, auto-remediates, or runs Docker.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class AssessmentSDKError(RuntimeError):
    """Raised when an Assessment SDK operation cannot complete safely."""


class AssessmentClient:
    """Thin client for the CodeTrials AI Coding Agent Security Assessment."""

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
            raise AssessmentSDKError("base_url is required for remote Assessment API calls")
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
            raise AssessmentSDKError(f"{method} {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise AssessmentSDKError("repo_root is required for local Assessment operations")
        return self.repo_root

    def _latest(self, name: str) -> object | None:
        from codetrials.pilot_appliance.store import ASSESSMENT_STORE

        return ASSESSMENT_STORE.load_latest(self._root(), name)

    def _latest_dict(self, name: str) -> dict[str, object] | None:
        from codetrials.pilot_appliance.store import ASSESSMENT_STORE, latest_dict

        return latest_dict(ASSESSMENT_STORE, self._root(), name)

    def _scope(self) -> object:
        from codetrials.pilot_appliance.scope import build_scope

        raw = self._latest("assessment-scope.yaml")
        return build_scope(raw) if isinstance(raw, str) else None

    def validate_scope(self) -> dict[str, object]:
        """Validate the latest assessment scope."""
        if self.base_url:
            return self._request("/api/assessment/v1/scope/validate", "POST")
        from codetrials.pilot_appliance.scope import validate_scope

        return validate_scope(self._latest("assessment-scope.yaml"))

    def build_connection_plan(self) -> dict[str, object]:
        """Build a source-free connection plan."""
        if self.base_url:
            return self._request("/api/assessment/v1/connect/plan", "POST")
        from codetrials.pilot_appliance.connect import build_connection_plan
        from codetrials.pilot_appliance.store import ASSESSMENT_STORE

        plan = build_connection_plan(self._root(), self._scope())
        ASSESSMENT_STORE.save_latest(self._root(), "connection-plan.json", plan)
        return plan

    def run_connection_doctor(self) -> dict[str, object]:
        """Diagnose evidence connectors."""
        if self.base_url:
            return self._request("/api/assessment/v1/connect/doctor", "POST")
        from codetrials.pilot_appliance.connect import build_connection_doctor

        return build_connection_doctor(self._root(), self._scope())

    def run_assessment(self) -> dict[str, object]:
        """Orchestrate the assessment over available v3.x module proofs."""
        if self.base_url:
            return self._request("/api/assessment/v1/run", "POST")
        from codetrials.pilot_appliance.run import run_assessment
        from codetrials.pilot_appliance.store import ASSESSMENT_STORE

        run = run_assessment(
            self._root(), scope=self._scope(),
            connection_plan=self._latest_dict("connection-plan.json"))
        ASSESSMENT_STORE.save_latest(self._root(), "assessment-run.json", run)
        return run

    def collect_findings(self) -> dict[str, object]:
        """Collect and dedupe assessment findings."""
        if self.base_url:
            return self._request("/api/assessment/v1/findings/collect", "POST")
        from codetrials.pilot_appliance.findings import collect_findings
        from codetrials.pilot_appliance.store import ASSESSMENT_STORE

        findings = collect_findings(self._root(), run=self._latest_dict("assessment-run.json"))
        ASSESSMENT_STORE.save_latest(self._root(), "assessment-findings.json", findings)
        return findings

    def review_finding(self) -> dict[str, object]:
        """Generate the default finding review state."""
        if self.base_url:
            return self._request("/api/assessment/v1/findings/review", "POST")
        from codetrials.pilot_appliance.review import build_review_state
        from codetrials.pilot_appliance.store import ASSESSMENT_STORE

        state = build_review_state(self._latest_dict("assessment-findings.json"))
        ASSESSMENT_STORE.save_latest(self._root(), "finding-review-state.json", state)
        return state

    def build_remediation_roadmap(self) -> dict[str, object]:
        """Build the remediation roadmap model."""
        if self.base_url:
            return self._request("/api/assessment/v1/remediation/roadmap", "POST")
        from codetrials.pilot_appliance.remediation import build_roadmap

        return build_roadmap(self._latest_dict("assessment-findings.json"))

    def build_evidence_package(self) -> dict[str, object]:
        """Build the evidence bundle and signed proof."""
        if self.base_url:
            return self._request("/api/assessment/v1/evidence/package", "POST")
        from codetrials.pilot_appliance.proof import build_bundle, build_proof
        from codetrials.pilot_appliance.store import ASSESSMENT_STORE

        artifacts: dict[str, object] = {}
        for name in ("assessment-scope.yaml", "connection-plan.json", "assessment-run.json",
                     "assessment-findings.json", "finding-review-state.json",
                     "remediation-roadmap.md"):
            payload = self._latest(name)
            if payload is not None:
                artifacts[name] = payload
        bundle = build_bundle(artifacts)
        ASSESSMENT_STORE.save_latest(self._root(), "assessment-evidence-bundle.json", bundle)
        proof = build_proof(bundle)
        ASSESSMENT_STORE.save_latest(self._root(), "assessment-proof.json", proof)
        return {"bundle": bundle, "proof": proof}

    def generate_assessment_proof(self) -> dict[str, object]:
        """Build a signed assessment proof over the evidence bundle."""
        return cast("dict[str, object]", self.build_evidence_package()["proof"])

    def verify_assessment_proof(self, proof: dict[str, object] | None = None) -> dict[str, object]:
        """Verify an assessment proof."""
        if self.base_url:
            return self._request("/api/assessment/v1/proof/verify", "POST", proof)
        from codetrials.pilot_appliance.proof import explain_proof, verify_proof

        target = proof if proof is not None else (self._latest_dict("assessment-proof.json") or {})
        return {"verified": verify_proof(target), "verification": explain_proof(target)}

    def generate_report(self) -> dict[str, object]:
        """Build the buyer-ready assessment report model."""
        if self.base_url:
            return self._request("/api/assessment/v1/report", "GET")
        return self._report_model()

    def generate_security_review_package(self) -> dict[str, object]:
        """Return the security review package manifest."""
        if self.base_url:
            return self._request("/api/assessment/v1/security-review-package", "GET")
        from codetrials.pilot_appliance.security_review import build_package_manifest

        return build_package_manifest()

    def generate_success_summary(self) -> dict[str, object]:
        """Build source-free pilot success metrics."""
        if self.base_url:
            return self._request("/api/assessment/v1/success-summary", "GET")
        from codetrials.pilot_appliance.review import review_summary
        from codetrials.pilot_appliance.success import build_success_metrics

        review_state = self._latest_dict("finding-review-state.json")
        return build_success_metrics(
            findings=self._latest_dict("assessment-findings.json"),
            review_summary=review_summary(review_state) if review_state else None,
            connection_plan=self._latest_dict("connection-plan.json"),
            run=self._latest_dict("assessment-run.json"),
            proof=self._latest_dict("assessment-proof.json"))

    def generate_renewal_proposal(self) -> str:
        """Render the continuous-monitoring renewal proposal (markdown)."""
        from codetrials.pilot_appliance.success import build_renewal_proposal

        return build_renewal_proposal(self.generate_success_summary())

    def _report_model(self) -> dict[str, object]:
        from codetrials.pilot_appliance.reports import build_report

        return build_report(
            scope=self._scope(),
            connection_plan=self._latest_dict("connection-plan.json"),
            run=self._latest_dict("assessment-run.json"),
            findings=self._latest_dict("assessment-findings.json"),
            proof=self._latest_dict("assessment-proof.json"))


__all__ = ["AssessmentClient", "AssessmentSDKError"]
