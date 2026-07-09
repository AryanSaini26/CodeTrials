"""CodeTrials Production Pilot Runtime SDK (Python).

The pilot SDK exposes the local-first Production Pilot Runtime through small,
source-free helpers. Use ``repo_root`` for in-process local operation, or
``base_url`` to talk to the `/api/pilot/v1/*` API exposed by the dashboard/API
server.

    from codetrials_pilot import PilotClient

    pilot = PilotClient(repo_root=".")
    pilot.init_pilot()
    pilot.ingest_pilot_mcp_event({
        "event_type": "mcp_tool_call",
        "tool_category": "github",
        "permission_category": "github_pr_create",
        "input_label": "repo_internal",
        "output_label": "public",
        "decision_category": "allowed",
    })
    telemetry = pilot.normalize_pilot_telemetry()
    privacy = pilot.check_pilot_privacy(telemetry)

SDK payloads intentionally carry categories, labels, hashes, decisions, and
aggregate state only. Raw prompts, logs, diffs, source code, and secrets are
rejected before persistence.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import Literal, cast

PilotDeployTarget = Literal["docker-compose", "helm"]
PilotGitHubProfile = Literal[
    "observe-only", "pr-protection", "adr-monitoring", "trust-evidence"
]


class PilotSDKError(RuntimeError):
    """Raised when a pilot SDK operation cannot be completed safely."""


class PilotClient:
    """Thin client for the CodeTrials Production Pilot Runtime."""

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

    # --- HTTP helpers -----------------------------------------------------

    def _url(self, path: str) -> str:
        if self.base_url is None:
            raise PilotSDKError("base_url is required for remote pilot API calls")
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
            raise PilotSDKError(f"GET {path} did not return a JSON object")
        return cast(dict[str, object], payload)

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
            raise PilotSDKError(f"POST {path} did not return a JSON object")
        return cast(dict[str, object], result)

    # --- local helpers ----------------------------------------------------

    def _root(self) -> Path:
        if self.repo_root is None:
            raise PilotSDKError("repo_root is required for local pilot SDK operations")
        return self.repo_root

    def _latest(self) -> Path:
        from codetrials.pilot.runtime_store import pilot_latest

        return pilot_latest(self._root())

    def _write_source_event(self, source: str, event: dict[str, object]) -> dict[str, object]:
        from codetrials.pilot.runtime_store import pilot_latest, public_safe

        if not public_safe(event):
            raise PilotSDKError("pilot event contains forbidden private fields")
        latest = pilot_latest(self._root())
        latest.mkdir(parents=True, exist_ok=True)
        filename = {
            "github": "github-normalized.json",
            "mcp": "mcp-normalized.json",
            "ci": "ci-normalized.json",
            "agent": "agent-normalized.json",
        }[source]
        path = latest / filename
        events: list[dict[str, object]] = []
        if path.is_file():
            payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload_obj, dict) and isinstance(payload_obj.get("events"), list):
                for item in cast(list[object], payload_obj["events"]):
                    if isinstance(item, dict):
                        events.append(cast(dict[str, object], item))
        events.append(event)
        payload: dict[str, object] = {
            "schema_version": "2.7",
            "source": source,
            "event_count": len(events),
            "events": events,
            "privacy": (
                "source-free SDK payload; raw prompts, logs, diffs, code, and secrets omitted"
            ),
        }
        if not public_safe(payload):
            raise PilotSDKError("pilot event payload contains forbidden private fields")
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return payload

    # --- public methods ---------------------------------------------------

    def init_pilot(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/pilot/v1/init")
        from codetrials.pilot.runtime_store import init_runtime_layout, status_summary

        init_runtime_layout(self._root())
        return status_summary(self._root())

    def get_pilot_status(self) -> dict[str, object]:
        if self.base_url:
            return self._get("/api/pilot/v1/status")
        from codetrials.pilot.runtime_store import status_summary

        return status_summary(self._root())

    def generate_pilot_deploy_bundle(
        self,
        out: str | Path,
        *,
        target: PilotDeployTarget = "docker-compose",
    ) -> dict[str, object]:
        from codetrials.pilot.deploy import generate_deploy_bundle

        return generate_deploy_bundle(target, Path(out)).to_dict()

    def generate_pilot_github_manifest(
        self,
        *,
        profile: PilotGitHubProfile = "observe-only",
        name: str = "CodeTrials Pilot Runtime",
        url: str = "https://github.com/AryanSaini26/CodeTrials",
        webhook_url: str = "https://example.invalid/codetrials/pilot/webhook",
    ) -> dict[str, object]:
        from codetrials.pilot.github_app import build_manifest

        return build_manifest(profile, name=name, url=url, webhook_url=webhook_url)

    def ingest_pilot_github_event(self, event: dict[str, object]) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/pilot/v1/github/events", {"events": [event]})
        return self._write_source_event("github", event)

    def ingest_pilot_mcp_event(self, event: dict[str, object]) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/pilot/v1/mcp/events", {"events": [event]})
        return self._write_source_event("mcp", event)

    def ingest_pilot_ci_event(self, event: dict[str, object]) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/pilot/v1/ci/events", {"events": [event]})
        return self._write_source_event("ci", event)

    def ingest_pilot_agent_event(self, event: dict[str, object]) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/pilot/v1/agents/events", {"events": [event]})
        return self._write_source_event("agent", event)

    def normalize_pilot_telemetry(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/pilot/v1/telemetry/normalize")
        from codetrials.pilot.telemetry_normalizer import SOURCE_FILENAMES, normalize_sources

        latest = self._latest()
        sources = {
            source: latest / filename
            for source, filename in SOURCE_FILENAMES.items()
            if (latest / filename).is_file()
        }
        if not sources:
            raise PilotSDKError("no pilot telemetry sources found")
        return normalize_sources(sources, latest / "normalized-telemetry.json")

    def check_pilot_privacy(
        self,
        telemetry: dict[str, object] | None = None,
        *,
        profile: str = "source-free",
    ) -> dict[str, object]:
        if self.base_url:
            payload: dict[str, object] = {"profile": profile}
            if telemetry is not None:
                payload["telemetry"] = telemetry
            return self._post("/api/pilot/v1/privacy/check", payload)
        from codetrials.pilot.privacy import build_policy, check_telemetry

        if telemetry is None:
            payload_obj: object = json.loads(
                (self._latest() / "normalized-telemetry.json").read_text(encoding="utf-8")
            )
            if not isinstance(payload_obj, dict):
                raise PilotSDKError("normalized pilot telemetry must be a JSON object")
            telemetry = cast(dict[str, object], payload_obj)
        result = check_telemetry(telemetry, build_policy(profile))
        (self._latest() / "privacy-check.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        return result

    def run_pilot_refresh(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/pilot/v1/refresh")
        from codetrials.pilot.refresh import refresh_once

        return refresh_once(self._root(), out=self._latest() / "refresh-result.json")

    def get_pilot_health(self) -> dict[str, object]:
        if self.base_url:
            return self._get("/api/pilot/v1/health")
        from codetrials.pilot.health import build_health

        return build_health(self._root()).to_dict()

    def get_pilot_proof(self, proof_id: str = "latest") -> dict[str, object]:
        if self.base_url:
            return self._get(f"/api/pilot/v1/proofs/{proof_id}")
        proof_path = self._latest() / "pilot-proof.json"
        payload_obj: object = json.loads(proof_path.read_text(encoding="utf-8"))
        if not isinstance(payload_obj, dict):
            raise PilotSDKError("pilot proof must be a JSON object")
        return cast(dict[str, object], payload_obj)

    def verify_pilot_proof(self, proof_id: str = "latest") -> dict[str, object]:
        if self.base_url:
            return self._post(f"/api/pilot/v1/proofs/{proof_id}/verify")
        from codetrials.pilot.proof import verify_pilot_proof

        return verify_pilot_proof(self._root(), self._latest() / "pilot-proof.json")

    def get_pilot_metrics(self) -> dict[str, object]:
        if self.base_url:
            return self._get("/api/pilot/v1/metrics")
        from codetrials.pilot.metrics import build_metrics

        return build_metrics(self._root()).model_dump(mode="json")


__all__ = ["PilotClient", "PilotSDKError"]
