"""CodeTrials Agentic Change Assurance SDK (Python).

The Change SDK drives source-free change assurance through either in-process local helpers
(``repo_root``) or the ``/api/change/v1/*`` API (``base_url``). Responses contain labels, states,
hashes, buckets, and recommendations only — never source code, diffs, prompts, logs, paths, URLs,
repo names, emails, or secrets.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import cast


class ChangeSDKError(RuntimeError):
    """Raised when a Change SDK operation cannot complete safely."""


class ChangeClient:
    """Thin client for CodeTrials Agentic Change Assurance."""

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
            raise ChangeSDKError("base_url is required for remote change API calls")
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
            raise ChangeSDKError(f"GET {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _post(
        self,
        path: str,
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        data = json.dumps(payload or {}).encode("utf-8")
        request = urllib.request.Request(self._url(path), data=data, method="POST")
        for key, value in self._headers().items():
            request.add_header(key, value)
        with urllib.request.urlopen(request) as response:
            result: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(result, dict):
            raise ChangeSDKError(f"POST {path} did not return a JSON object")
        return cast("dict[str, object]", result)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise ChangeSDKError("repo_root is required for local change SDK operations")
        return self.repo_root

    def _save(self, name: str, payload: object, *, state: str, artifact: str) -> dict[str, object]:
        from codetrials.change.common import hash_obj
        from codetrials.change.store import init_layout, save_latest

        init_layout(self._root())
        save_latest(self._root(), name, payload)
        return {
            "schema_version": "3.3",
            "state": state,
            "artifact": artifact,
            "artifact_hash": hash_obj(payload),
            "label": "local_demo",
            "privacy": "source-free SDK response; artifact bodies are bucketed and public-safe",
        }

    def _load_artifacts(self) -> dict[str, object]:
        from codetrials.change.store import load_latest

        names = (
            "change-record.json",
            "scanner-evidence.json",
            "agentic-context.json",
            "coactive-change-risk.json",
            "change-policy-decision.json",
            "change-evidence-bundle.json",
            "agentic-change-provenance.json",
            "change-assurance-report.html",
        )
        return {
            name: value
            for name in names
            if (value := load_latest(self._root(), name)) is not None
        }

    def ingest_change_record(self, payload: dict[str, object]) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/change/v1/record", payload)
        from codetrials.change.record import ingest_fixture

        record = ingest_fixture(payload)
        response = self._save(
            "change-record.json",
            record,
            state="change_record_ready",
            artifact="change_record",
        )
        response.update({"change_id": record["change_id"], "change_hash": record["change_hash"]})
        return response

    def ingest_scanner_evidence(self, payload: dict[str, object]) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/change/v1/scanner-evidence", payload)
        from codetrials.change.scanner import ingest_fixture

        evidence = ingest_fixture(payload)
        response = self._save(
            "scanner-evidence.json",
            evidence,
            state=str(evidence["state"]),
            artifact="scanner_evidence",
        )
        response.update(
            {
                "scanner_count": evidence["scanner_count"],
                "overall_status_bucket": evidence["overall_status_bucket"],
            }
        )
        return response

    def link_agentic_context(self, change_hash: str = "") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/change/v1/context/link", {"change_hash": change_hash})
        from codetrials.change.context import link_from_base

        context = link_from_base(self._root() / ".codetrials", change_hash=change_hash)
        response = self._save(
            "agentic-context.json",
            context,
            state=str(context["state"]),
            artifact="agentic_context",
        )
        response["linked_area_count"] = context["linked_area_count"]
        return response

    def analyze_conflicts(self, payload: dict[str, object] | None = None) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/change/v1/conflicts/analyze", payload or {})
        from codetrials.change.conflicts import analyze_conflicts

        conflicts = analyze_conflicts(payload or {})
        response = self._save(
            "coactive-change-risk.json",
            conflicts,
            state=str(conflicts["state"]),
            artifact="coactive_change_risk",
        )
        response["overall_conflict_risk_bucket"] = conflicts["overall_conflict_risk_bucket"]
        return response

    def evaluate_policy(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/change/v1/policy/evaluate")
        from codetrials.change.policy import evaluate_policy
        from codetrials.change.store import load_latest

        decision = evaluate_policy(
            cast("dict[str, object] | None", load_latest(self._root(), "change-record.json")),
            cast("dict[str, object] | None", load_latest(self._root(), "scanner-evidence.json")),
            cast("dict[str, object] | None", load_latest(self._root(), "agentic-context.json")),
            cast(
                "dict[str, object] | None",
                load_latest(self._root(), "coactive-change-risk.json"),
            ),
        )
        response = self._save(
            "change-policy-decision.json",
            decision,
            state=str(decision["state"]),
            artifact="change_policy_decision",
        )
        response.update(
            {
                "recommendation": decision["recommendation"],
                "decision_state": decision["decision_state"],
            }
        )
        return response

    def build_evidence_bundle(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/change/v1/evidence/build")
        from codetrials.change.evidence import build_bundle

        bundle = build_bundle(self._load_artifacts())
        response = self._save(
            "change-evidence-bundle.json",
            bundle,
            state=str(bundle["state"]),
            artifact="change_evidence_bundle",
        )
        response["recommendation"] = bundle["recommendation"]
        return response

    def export_provenance(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/change/v1/provenance/export")
        from codetrials.change.provenance import export_provenance

        provenance = export_provenance(self._load_artifacts())
        response = self._save(
            "agentic-change-provenance.json",
            provenance,
            state=str(provenance["state"]),
            artifact="agentic_change_provenance",
        )
        response["policy_decision"] = provenance["policy_decision"]
        return response

    def generate_change_proof(self) -> dict[str, object]:
        from codetrials.change.proof import build_proof
        from codetrials.change.store import save_latest

        if self.base_url:
            raise ChangeSDKError("generate_change_proof is local-only; use proof/verify remotely")
        proof = build_proof(self._load_artifacts()).to_dict()
        save_latest(self._root(), "change-assurance-proof.json", proof)
        return proof

    def verify_change_proof(self, proof: dict[str, object]) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/change/v1/proof/verify", proof)
        from codetrials.change.proof import proof_from_dict, verify_proof

        parsed = proof_from_dict(proof)
        valid = verify_proof(parsed)
        return {
            "schema_version": "3.3",
            "state": "change_proof_valid" if valid else "change_proof_invalid",
            "proof_id": parsed.proof_id,
            "valid": valid,
            "label": "local_demo",
        }

    def generate_change_report(self) -> dict[str, object]:
        if self.base_url:
            return self._get("/api/change/v1/report")
        from codetrials.change.report import build_report_data, render_html, render_markdown
        from codetrials.change.store import save_latest

        data = build_report_data(self._load_artifacts(), proof_valid=None)
        html = render_html(data)
        markdown = render_markdown(data)
        save_latest(self._root(), "change-assurance-report.html", html)
        save_latest(self._root(), "change-assurance-report.md", markdown)
        return {
            "schema_version": "3.3",
            "state": "change_report_ready",
            "label": "local_demo",
            "report": data,
        }

    def get_recommendation(self) -> dict[str, object]:
        if self.base_url:
            return self._get("/api/change/v1/recommendation")
        from codetrials.change.store import load_latest

        decision = cast(
            "dict[str, object] | None",
            load_latest(self._root(), "change-policy-decision.json"),
        )
        return {
            "schema_version": "3.3",
            "state": "change_recommendation_ready",
            "recommendation": str((decision or {}).get("recommendation", "insufficient_evidence")),
            "decision_state": str(
                (decision or {}).get("decision_state", "change_insufficient_evidence")
            ),
            "label": "local_demo",
        }
