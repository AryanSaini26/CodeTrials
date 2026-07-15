"""CodeTrials Control Tower SDK (Python).

Reads or builds source-free continuous-monitoring artifacts through either local helpers
(``repo_root``) or the ``/api/control-tower/v1/*`` API (``base_url``). Responses carry hashes,
buckets, categories, reason codes, and signatures only — never source, names, URLs, paths, secrets,
SIEM/webhook destinations, or cloud ids. No operation runs a daemon, exports, opens tickets, or
remediates.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class ControlTowerSDKError(RuntimeError):
    """Raised when a Control Tower SDK operation cannot complete safely."""


class ControlTowerClient:
    """Thin client for the CodeTrials Control Tower."""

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
            raise ControlTowerSDKError("base_url is required for remote Control Tower API calls")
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
            raise ControlTowerSDKError(f"{method} {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise ControlTowerSDKError("repo_root is required for local Control Tower operations")
        return self.repo_root

    def _local(self, name: str) -> dict[str, object] | None:
        from codetrials.control_tower.store import load_latest

        payload = load_latest(self._root(), name)
        return cast("dict[str, object]", payload) if isinstance(payload, dict) else None

    def create_snapshot(self) -> dict[str, object]:
        """Create a source-free posture snapshot from available artifacts."""
        if self.base_url:
            return self._request("/api/control-tower/v1/snapshot/create", "POST")
        from codetrials.control_tower.snapshot import build_from_repo
        from codetrials.control_tower.store import load_latest, save_latest

        previous = load_latest(self._root(), "posture-snapshot.json")
        snapshot = build_from_repo(self._root())
        if previous is not None:
            save_latest(self._root(), "previous-snapshot.json", previous)
        save_latest(self._root(), "posture-snapshot.json", snapshot)
        return snapshot

    def compare_drift(self) -> dict[str, object]:
        """Compare the current and previous snapshots for risk drift."""
        if self.base_url:
            return self._request("/api/control-tower/v1/drift/compare", "POST")
        from codetrials.control_tower.drift import compare
        from codetrials.control_tower.store import save_latest

        result = compare(
            self._local("previous-snapshot.json"), self._local("posture-snapshot.json"))
        save_latest(self._root(), "risk-drift.json", result)
        return result

    def validate_controls(self) -> dict[str, object]:
        """Validate continuous controls against the posture snapshot."""
        if self.base_url:
            return self._request("/api/control-tower/v1/controls/validate", "POST")
        from codetrials.control_tower.controls import validate_controls
        from codetrials.control_tower.store import save_latest

        result = validate_controls(self._local("posture-snapshot.json"))
        save_latest(self._root(), "control-validation-status.json", result)
        return result

    def evaluate_slo(self) -> dict[str, object]:
        """Evaluate policy SLOs against the posture snapshot."""
        if self.base_url:
            return self._request("/api/control-tower/v1/slo/evaluate", "POST")
        from codetrials.control_tower.slo import evaluate_slos
        from codetrials.control_tower.store import save_latest

        result = evaluate_slos(self._local("posture-snapshot.json"))
        save_latest(self._root(), "policy-slo-status.json", result)
        return result

    def prioritize_triage(self) -> dict[str, object]:
        """Prioritize what to fix first."""
        if self.base_url:
            return self._request("/api/control-tower/v1/triage/prioritize", "POST")
        from codetrials.control_tower.store import save_latest
        from codetrials.control_tower.triage import prioritize

        result = prioritize(
            self._local("risk-drift.json"), self._local("control-validation-status.json"),
            self._local("policy-slo-status.json"), self._local("posture-snapshot.json"))
        save_latest(self._root(), "triage-plan.json", result)
        return result

    def mobilize_remediation(self) -> dict[str, object]:
        """Build a dry-run mobilization plan."""
        if self.base_url:
            return self._request("/api/control-tower/v1/remediation/mobilize", "POST")
        from codetrials.control_tower.mobilization import build_plan
        from codetrials.control_tower.store import save_latest

        plan = build_plan(self._local("triage-plan.json"))
        save_latest(self._root(), "mobilization-plan.json", plan)
        return plan

    def preview_alerts(self, profile: str = "security-team") -> dict[str, object]:
        """Build a source-free alert preview."""
        if self.base_url:
            return self._request("/api/control-tower/v1/alerts/preview", "POST")
        from codetrials.control_tower.exports import build_alert_preview
        from codetrials.control_tower.store import save_latest

        preview = build_alert_preview(
            profile, snapshot=self._local("posture-snapshot.json"),
            drift=self._local("risk-drift.json"), slo=self._local("policy-slo-status.json"),
            triage=self._local("triage-plan.json"))
        save_latest(self._root(), "alert-preview.json", preview)
        return preview

    def preview_tickets(self, profile: str = "engineering") -> dict[str, object]:
        """Build a source-free ticket preview."""
        if self.base_url:
            return self._request("/api/control-tower/v1/tickets/preview", "POST")
        from codetrials.control_tower.exports import build_ticket_preview
        from codetrials.control_tower.store import save_latest

        preview = build_ticket_preview(
            profile, snapshot=self._local("posture-snapshot.json"),
            triage=self._local("triage-plan.json"),
            mobilization=self._local("mobilization-plan.json"))
        save_latest(self._root(), "ticket-preview.json", preview)
        return preview

    def generate_weekly_digest(self) -> dict[str, object]:
        """Build the weekly digest data model."""
        if self.base_url:
            return self._request("/api/control-tower/v1/digest/weekly", "GET")
        from codetrials.control_tower.digests import build_digest_from_store

        return build_digest_from_store(self._root(), period="weekly")

    def generate_monthly_report(self) -> dict[str, object]:
        """Build the monthly report data model."""
        if self.base_url:
            raise ControlTowerSDKError("generate_monthly_report is a local operation")
        from codetrials.control_tower.digests import build_digest_from_store

        return build_digest_from_store(self._root(), period="monthly")

    def build_evidence_bundle(self) -> dict[str, object]:
        """Assemble the source-free Control Tower evidence bundle."""
        if self.base_url:
            raise ControlTowerSDKError("build_evidence_bundle is a local operation")
        from codetrials.control_tower.evidence import (
            OPTIONAL_ARTIFACTS,
            REQUIRED_ARTIFACTS,
            build_bundle,
        )
        from codetrials.control_tower.store import save_latest

        artifacts: dict[str, object] = {}
        for name in (*REQUIRED_ARTIFACTS, *OPTIONAL_ARTIFACTS):
            payload = self._local(name)
            if payload is not None:
                artifacts[name] = payload
        bundle = build_bundle(artifacts)
        save_latest(self._root(), "control-tower-evidence-bundle.json", bundle)
        return bundle

    def generate_proof(self) -> dict[str, object]:
        """Build a signed continuous-monitoring proof."""
        if self.base_url:
            raise ControlTowerSDKError("generate_proof is a local operation")
        from codetrials.control_tower.proof import build_proof
        from codetrials.control_tower.store import save_latest

        proof = build_proof(
            self._local("control-tower-evidence-bundle.json"),
            self._local("posture-snapshot.json"))
        save_latest(self._root(), "control-tower-proof.json", proof)
        return proof

    def verify_proof(self) -> dict[str, object]:
        """Verify the latest continuous-monitoring proof."""
        if self.base_url:
            return self._request("/api/control-tower/v1/proof/verify", "POST")
        from codetrials.control_tower.proof import explain_proof, verify_proof

        proof = self._local("control-tower-proof.json") or {}
        return {
            "verified": verify_proof(proof),
            "verification": explain_proof(proof),
            "label": "local_demo",
        }

    def generate_report(self) -> dict[str, object]:
        """Build a source-free Control Tower report."""
        if self.base_url:
            return self._request("/api/control-tower/v1/report", "GET")
        from codetrials.control_tower.reports import build_report_from_store

        return build_report_from_store(self._root())


__all__ = ["ControlTowerClient", "ControlTowerSDKError"]
