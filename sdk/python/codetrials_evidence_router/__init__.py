"""CodeTrials Evidence Router SDK (Python).

Normalizes findings, links evidence, decides routing, generates OCSF/ECS events and destination
previews, and verifies export proofs through either local helpers (``repo_root``) or the
``/api/evidence-router/v1/*`` API (``base_url``). Responses carry hashes, buckets, categories,
reason codes, and signatures only — never source, names, URLs, paths, secrets, destination
identifiers, or cloud ids. No operation sends a real event, opens a ticket, or remediates.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class EvidenceRouterSDKError(RuntimeError):
    """Raised when an Evidence Router SDK operation cannot complete safely."""


class EvidenceRouterClient:
    """Thin client for the CodeTrials Evidence Router."""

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
            raise EvidenceRouterSDKError("base_url is required for remote Evidence Router API")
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
            raise EvidenceRouterSDKError(f"{method} {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise EvidenceRouterSDKError("repo_root is required for local Evidence Router ops")
        return self.repo_root

    def _local(self, name: str) -> dict[str, object] | None:
        from codetrials.evidence_router.store import load_latest

        payload = load_latest(self._root(), name)
        return cast("dict[str, object]", payload) if isinstance(payload, dict) else None

    def _latest_finding(self) -> dict[str, object]:
        return self._local("normalized-finding.json") or self._local("finding.json") or {}

    def normalize_finding(self, raw: dict[str, object] | None = None) -> dict[str, object]:
        """Normalize a finding into the canonical source-free model."""
        if self.base_url:
            return self._request("/api/evidence-router/v1/finding/normalize", "POST", raw)
        from codetrials.evidence_router.finding import normalize_finding
        from codetrials.evidence_router.store import save_latest

        finding = normalize_finding(raw if raw is not None else self._latest_finding())
        save_latest(self._root(), "normalized-finding.json", finding)
        return finding

    def link_evidence(self) -> dict[str, object]:
        """Link the latest finding to source-free evidence across CodeTrials."""
        if self.base_url:
            return self._request("/api/evidence-router/v1/evidence/link", "POST")
        from codetrials.evidence_router.evidence import link_evidence
        from codetrials.evidence_router.store import save_latest

        evidence = link_evidence(self._root(), self._latest_finding())
        save_latest(self._root(), "routing-evidence.json", evidence)
        return evidence

    def decide_route(self, profile: str = "slack-security") -> dict[str, object]:
        """Decide where the latest finding should route."""
        if self.base_url:
            return self._request(
                "/api/evidence-router/v1/route/decide", "POST", {"profile": profile})
        from codetrials.evidence_router.routing import decide_route
        from codetrials.evidence_router.store import save_latest

        decision = decide_route(
            self._latest_finding(), profile, evidence=self._local("routing-evidence.json"))
        save_latest(self._root(), "routing-decision.json", decision)
        return decision

    def normalize_ocsf(self) -> dict[str, object]:
        """Generate a source-free OCSF-style event."""
        if self.base_url:
            return self._request("/api/evidence-router/v1/normalize/ocsf", "POST")
        from codetrials.evidence_router.normalize import to_ocsf
        from codetrials.evidence_router.store import save_latest

        event = to_ocsf(self._latest_finding())
        save_latest(self._root(), "ocsf-event.json", event)
        return event

    def normalize_ecs(self) -> dict[str, object]:
        """Generate a source-free ECS-style event."""
        if self.base_url:
            return self._request("/api/evidence-router/v1/normalize/ecs", "POST")
        from codetrials.evidence_router.normalize import to_ecs
        from codetrials.evidence_router.store import save_latest

        event = to_ecs(self._latest_finding())
        save_latest(self._root(), "ecs-event.json", event)
        return event

    def _preview(self, path: str, name: str, builder: str) -> dict[str, object]:
        if self.base_url:
            return self._request(path, "POST")
        import codetrials.evidence_router.previews as previews_mod
        from codetrials.evidence_router.store import save_latest

        build = cast("object", getattr(previews_mod, builder))
        preview = cast("dict[str, object]", build(self._latest_finding()))  # type: ignore[operator]
        save_latest(self._root(), name, preview)
        return preview

    def preview_slack(self) -> dict[str, object]:
        """Generate a source-free Slack alert preview."""
        return self._preview(
            "/api/evidence-router/v1/preview/slack", "slack-alert-preview.json", "preview_slack")

    def preview_jira(self) -> dict[str, object]:
        """Generate a source-free Jira ticket preview."""
        return self._preview(
            "/api/evidence-router/v1/preview/jira", "jira-ticket-preview.json", "preview_jira")

    def preview_linear(self) -> dict[str, object]:
        """Generate a source-free Linear ticket preview."""
        return self._preview(
            "/api/evidence-router/v1/preview/linear", "linear-ticket-preview.json",
            "preview_linear")

    def preview_github(self) -> dict[str, object]:
        """Generate a source-free GitHub issue preview."""
        return self._preview(
            "/api/evidence-router/v1/preview/github", "github-issue-preview.json",
            "preview_github_issue")

    def preview_pagerduty(self) -> dict[str, object]:
        """Generate a source-free PagerDuty event preview."""
        return self._preview(
            "/api/evidence-router/v1/preview/pagerduty", "pagerduty-event-preview.json",
            "preview_pagerduty")

    def preview_siem(self) -> dict[str, object]:
        """Generate a source-free Splunk HEC preview."""
        return self._preview(
            "/api/evidence-router/v1/preview/siem", "splunk-hec-preview.json", "preview_splunk")

    def generate_export_proof(self) -> dict[str, object]:
        """Build a signed export proof over the latest routing artifacts."""
        from codetrials.evidence_router.export_proof import build_export_proof
        from codetrials.evidence_router.store import save_latest

        proof = build_export_proof(
            finding=self._local("normalized-finding.json"),
            evidence=self._local("routing-evidence.json"),
            decision=self._local("routing-decision.json"),
            normalized_event=self._local("ocsf-event.json"),
            preview=self._local("slack-alert-preview.json"))
        if not self.base_url:
            save_latest(self._root(), "export-proof.json", proof)
        return proof

    def verify_export_proof(self, proof: dict[str, object] | None = None) -> dict[str, object]:
        """Verify an export proof."""
        if self.base_url:
            return self._request("/api/evidence-router/v1/export-proof/verify", "POST", proof)
        from codetrials.evidence_router.export_proof import (
            explain_export_proof,
            verify_export_proof,
        )

        target = proof if proof is not None else (self._local("export-proof.json") or {})
        return {
            "verified": verify_export_proof(target),
            "verification": explain_export_proof(target),
        }

    def get_health(self) -> dict[str, object]:
        """Return a source-free integration health report."""
        if self.base_url:
            return self._request("/api/evidence-router/v1/health", "GET")
        from codetrials.evidence_router.health import build_health

        return build_health(
            finding=self._local("normalized-finding.json"),
            evidence=self._local("routing-evidence.json"),
            preview=self._local("slack-alert-preview.json"),
            export_proof=self._local("export-proof.json"))

    def generate_report(self) -> dict[str, object]:
        """Build a source-free Evidence Router report."""
        if self.base_url:
            return self._request("/api/evidence-router/v1/report", "GET")
        from codetrials.evidence_router.reports import build_bundle, build_report

        bundle = build_bundle(
            finding=self._local("normalized-finding.json"),
            evidence=self._local("routing-evidence.json"),
            decision=self._local("routing-decision.json"),
            ocsf_event=self._local("ocsf-event.json"),
            ecs_event=self._local("ecs-event.json"),
            export_proof=self._local("export-proof.json"))
        return build_report(bundle)


__all__ = ["EvidenceRouterClient", "EvidenceRouterSDKError"]
