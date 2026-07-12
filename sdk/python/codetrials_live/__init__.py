"""CodeTrials Live GitHub + CI Pilot Bridge SDK (Python).

The Live SDK drives v3.4 source-free pilot flows through either local helpers
(``repo_root``) or the ``/api/live/v1/*`` API (``base_url``). Responses contain
states, hashes, categories, buckets, recommendations, proof status, and generated
workflow text only — never source code, diffs, prompts, logs, repo names, URLs,
identities, or secrets.
"""

from __future__ import annotations

import json
import tempfile
import urllib.request
from pathlib import Path
from typing import Any, cast


class LiveSDKError(RuntimeError):
    """Raised when a Live SDK operation cannot complete safely."""


class LiveClient:
    """Thin client for CodeTrials Live GitHub + CI Pilot Bridge."""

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
            raise LiveSDKError("base_url is required for remote live API calls")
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
            raise LiveSDKError(f"GET {path} did not return a JSON object")
        return cast("dict[str, object]", payload)

    def _post(self, path: str, payload: dict[str, object] | None = None) -> dict[str, object]:
        data = json.dumps(payload or {}).encode("utf-8")
        request = urllib.request.Request(self._url(path), data=data, method="POST")
        for key, value in self._headers().items():
            request.add_header(key, value)
        with urllib.request.urlopen(request) as response:
            result: object = json.loads(response.read().decode("utf-8"))
        if not isinstance(result, dict):
            raise LiveSDKError(f"POST {path} did not return a JSON object")
        return cast("dict[str, object]", result)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise LiveSDKError("repo_root is required for local live SDK operations")
        return self.repo_root

    def normalize_webhook_fixture(self, fixture: dict[str, object]) -> dict[str, object]:
        """Normalize a GitHub webhook fixture into a source-free live event."""

        if self.base_url:
            return self._post("/api/live/v1/webhook/normalize", fixture)
        from codetrials.change.common import hash_obj
        from codetrials.live.events import normalize_envelope
        from codetrials.live.store import init_layout, save_latest

        init_layout(self._root())
        normalized = normalize_envelope(fixture, source="sdk-live-webhook")
        save_latest(self._root(), "normalized-event.json", normalized)
        return {
            "schema_version": "3.4",
            "state": normalized["state"],
            "artifact": "normalized_event",
            "artifact_hash": hash_obj(normalized),
            "event_category": normalized["event_category"],
            "action_category": normalized["action_category"],
            "normalized_event": normalized,
            "label": "pilot_candidate",
            "privacy": "source-free live SDK normalized event response",
        }

    def run_live_assurance(
        self,
        event: dict[str, object] | None = None,
        scanner: dict[str, object] | None = None,
    ) -> dict[str, object]:
        """Run live assurance from a normalized event and optional source-free scanner status."""

        if self.base_url:
            payload: dict[str, object] = {}
            if event is not None:
                payload["event"] = event
            if scanner is not None:
                payload["scanner"] = scanner
            return self._post("/api/live/v1/assurance/run", payload)
        from codetrials.live.assurance import run_assurance
        from codetrials.live.store import init_layout, load_latest, save_latest

        init_layout(self._root())
        active_event = event
        if active_event is None:
            loaded = load_latest(self._root(), "normalized-event.json")
            if not isinstance(loaded, dict):
                raise LiveSDKError("event is required when no normalized-event.json exists")
            active_event = cast("dict[str, object]", loaded)
        with tempfile.TemporaryDirectory(prefix="codetrials-live-sdk-") as tmp:
            tmpdir = Path(tmp)
            event_path = tmpdir / "normalized-event.json"
            event_path.write_text(json.dumps(active_event, sort_keys=True), encoding="utf-8")
            scanner_path: Path | None = None
            if scanner is not None:
                scanner_path = tmpdir / "scanner-evidence.json"
                scanner_path.write_text(json.dumps(scanner, sort_keys=True), encoding="utf-8")
            assurance = run_assurance(event_path=event_path, scanner_path=scanner_path)
        save_latest(self._root(), "assurance-run.json", assurance)
        for name, artifact in cast("dict[str, object]", assurance.get("artifacts", {})).items():
            save_latest(self._root(), name, artifact)
        return assurance

    def preview_check(self, assurance: dict[str, object] | None = None) -> dict[str, object]:
        """Render a source-free GitHub check preview."""

        if self.base_url:
            return self._post(
                "/api/live/v1/checks/preview",
                {"assurance": assurance} if assurance is not None else {},
            )
        from codetrials.live.checks import render_check_preview
        from codetrials.live.store import save_latest

        active = self._assurance_or_latest(assurance)
        preview = render_check_preview(active)
        save_latest(self._root(), "live-check-preview.json", preview)
        return preview

    def preview_pr_comment(self, assurance: dict[str, object] | None = None) -> dict[str, object]:
        """Render a source-free PR comment preview."""

        if self.base_url:
            return self._post(
                "/api/live/v1/comments/preview",
                {"assurance": assurance} if assurance is not None else {},
            )
        from codetrials.change.common import hash_obj
        from codetrials.live.comments import render_pr_comment
        from codetrials.live.store import save_latest

        markdown = render_pr_comment(self._assurance_or_latest(assurance))
        save_latest(self._root(), "live-pr-comment-preview.md", markdown)
        return {
            "schema_version": "3.4",
            "state": "pr_comment_preview_ready",
            "artifact": "live_pr_comment_preview",
            "artifact_hash": hash_obj(markdown),
            "markdown": markdown,
            "label": "pilot_candidate",
            "privacy": "source-free live SDK PR comment preview",
        }

    def get_live_health(self) -> dict[str, object]:
        """Return source-free live health for the configured repo or API."""

        if self.base_url:
            return self._get("/api/live/v1/health")
        from codetrials.live.health import build_health_report

        return build_health_report(self._root())

    def generate_ci_workflow(self, mode: str = "observe-only") -> dict[str, object]:
        """Generate a source-free GitHub Actions workflow template."""

        if self.base_url:
            return self._post("/api/live/v1/ci/workflow/generate", {"mode": mode})
        from codetrials.change.common import hash_obj
        from codetrials.live.ci import (
            render_github_actions_workflow,
            validate_github_actions_workflow,
        )
        from codetrials.live.store import init_layout, save_latest

        init_layout(self._root())
        workflow = render_github_actions_workflow(cast("Any", mode))
        validation = validate_github_actions_workflow(workflow)
        save_latest(self._root(), "codetrials-assurance.yml", workflow)
        return {
            "schema_version": "3.4",
            "state": validation["state"],
            "artifact": "github_actions_workflow",
            "artifact_hash": hash_obj(workflow),
            "mode": validation["mode"],
            "workflow": workflow,
            "validation": validation,
            "label": "pilot_candidate",
            "privacy": "source-free live SDK CI workflow response",
        }

    def _assurance_or_latest(self, assurance: dict[str, object] | None) -> dict[str, object]:
        if assurance is not None:
            return assurance
        from codetrials.live.store import load_latest

        loaded = load_latest(self._root(), "assurance-run.json")
        if not isinstance(loaded, dict):
            raise LiveSDKError("assurance is required when no assurance-run.json exists")
        return cast("dict[str, object]", loaded)
