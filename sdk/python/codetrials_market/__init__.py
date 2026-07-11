"""CodeTrials Public Launch Surface SDK (Python).

The Market SDK drives the source-free Public Launch Surface through either in-process local
helpers (``repo_root``) or the ``/api/market/v1/*`` API (``base_url``). Responses contain
artifact paths, hashes, labels, states, and counts. Private buyer data and artifact bodies are
not returned.
"""

from __future__ import annotations

import json
import urllib.request
from hashlib import sha256
from pathlib import Path
from typing import cast


class MarketSDKError(RuntimeError):
    """Raised when a Market SDK operation cannot complete safely."""


class MarketClient:
    """Thin client for the CodeTrials Public Launch Surface."""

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
            raise MarketSDKError("base_url is required for remote market API calls")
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
            raise MarketSDKError(f"GET {path} did not return a JSON object")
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
            raise MarketSDKError(f"POST {path} did not return a JSON object")
        return cast("dict[str, object]", result)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise MarketSDKError("repo_root is required for local market SDK operations")
        return self.repo_root

    def _latest(self) -> Path:
        from codetrials.market.runtime_store import init_market_layout

        return init_market_layout(self._root())

    def _rel(self, path: Path) -> str:
        try:
            return str(path.resolve().relative_to(self._root()))
        except ValueError:
            return path.name

    def _artifact_response(
        self,
        *,
        state: str,
        artifact: str,
        path: Path,
        extra: dict[str, object] | None = None,
    ) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": "3.1",
            "state": state,
            "artifact": artifact,
            "path": self._rel(path),
            "label": "local_demo",
            "privacy": "source-free SDK response; private artifact bodies omitted",
        }
        if path.is_file():
            content = path.read_bytes()
            payload["sha256"] = sha256(content).hexdigest()
            payload["size_bytes"] = len(content)
        if extra:
            payload.update(extra)
        return payload

    def generate_market_positioning(
        self,
        offer: str = "ai-coding-agent-security-assessment",
    ) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/market/v1/positioning", {"offer": offer})
        from codetrials.market.positioning import generate_positioning, write_positioning_json

        out = self._latest() / "positioning.json"
        positioning = generate_positioning(offer)
        write_positioning_json(out, offer=offer)
        return self._artifact_response(
            state="positioning_ready",
            artifact="positioning",
            path=out,
            extra={"offer": offer, "positioning": positioning.model_dump(mode="json")},
        )

    def generate_landing_page(self, profile: str = "security-platform") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/market/v1/landing-page", {"profile": profile})
        from codetrials.market.landing_page import write_landing_page

        latest = self._latest()
        markdown = latest / "landing-page.md"
        html = latest / "landing-page.html"
        write_landing_page(markdown, format_name="markdown", profile=profile)
        write_landing_page(html, format_name="html", profile=profile)
        return self._artifact_response(
            state="landing_page_ready",
            artifact="landing_page",
            path=html,
            extra={"profile": profile, "markdown_path": self._rel(markdown)},
        )

    def generate_demo_site(
        self,
        scenario: str = "ai-coding-agent-security-assessment",
    ) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/market/v1/demo-site", {"scenario": scenario})
        from codetrials.market.demo_site import generate_demo_site

        out = self._root() / "site" / "demo"
        generate_demo_site(out, scenario=scenario)
        return self._artifact_response(
            state="demo_site_ready",
            artifact="demo_site",
            path=out / "index.html",
            extra={"scenario": scenario, "directory": self._rel(out)},
        )

    def generate_report_gallery(self, source: str = ".codetrials") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/market/v1/report-gallery", {"source": source})
        from codetrials.market.report_gallery import generate_report_gallery

        out = self._root() / "site" / "reports"
        gallery = generate_report_gallery(self._root() / source, out)
        return self._artifact_response(
            state="report_gallery_ready",
            artifact="report_gallery",
            path=out / "index.html",
            extra={
                "directory": self._rel(out),
                "sample_count": len(gallery.samples),
                "warning_count": len(gallery.warnings),
            },
        )

    def generate_demo_request_schema(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/market/v1/demo-request/schema")
        from codetrials.market.demo_request import write_demo_request_schema

        out = self._latest() / "demo-request-schema.json"
        write_demo_request_schema(out)
        return self._artifact_response(
            state="demo_request_schema_ready",
            artifact="demo_request_schema",
            path=out,
        )

    def init_market_pipeline(self) -> dict[str, object]:
        if self.base_url:
            return self._post(
                "/api/market/v1/pipeline",
                {"add_sample_lead": False, "reset": True},
            )
        from codetrials.market.pipeline import write_pipeline

        out = self._latest() / "pipeline.json"
        write_pipeline(out)
        return self._artifact_response(
            state="pipeline_ready",
            artifact="pipeline",
            path=out,
            extra={"lead_count": 0},
        )

    def add_market_lead(
        self,
        *,
        persona: str = "appsec",
        stage: str = "discovery",
        source: str = "warm_intro",
    ) -> dict[str, object]:
        if self.base_url:
            return self._post(
                "/api/market/v1/pipeline",
                {"persona": persona, "stage": stage, "source": source, "reset": False},
            )
        from codetrials.market.pipeline import add_lead, load_pipeline

        out = self._latest() / "pipeline.json"
        lead = add_lead(out, persona=persona, stage=stage, source=source)
        pipeline = load_pipeline(out)
        return self._artifact_response(
            state="pipeline_ready",
            artifact="pipeline",
            path=out,
            extra={"lead": lead.model_dump(mode="json"), "lead_count": len(pipeline.leads)},
        )

    def move_market_lead(self, lead_id: str, *, stage: str) -> dict[str, object]:
        if self.base_url:
            return self._post(
                "/api/market/v1/pipeline",
                {"lead_id": lead_id, "stage": stage, "reset": False},
            )
        from codetrials.market.pipeline import load_pipeline, move_lead

        out = self._latest() / "pipeline.json"
        lead = move_lead(out, lead_id, stage=stage)
        pipeline = load_pipeline(out)
        return self._artifact_response(
            state="pipeline_lead_moved",
            artifact="pipeline",
            path=out,
            extra={"lead": lead.model_dump(mode="json"), "lead_count": len(pipeline.leads)},
        )

    def generate_sales_call_plan(self, persona: str = "appsec") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/market/v1/sales-call/plan", {"persona": persona})
        from codetrials.market.sales_call import write_call_plan, write_notes_template

        latest = self._latest()
        plan = latest / "discovery-call-plan.md"
        notes = latest / "call-notes-template.md"
        write_call_plan(plan, persona=persona)
        write_notes_template(notes, persona=persona)
        return self._artifact_response(
            state="sales_call_plan_ready",
            artifact="sales_call_plan",
            path=plan,
            extra={"persona": persona, "notes_template_path": self._rel(notes)},
        )

    def generate_pilot_conversion_plan(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/market/v1/pilot-conversion/plan")
        from codetrials.market.pilot_conversion import write_pilot_conversion_plan

        out = self._latest() / "pilot-conversion-plan.md"
        write_pilot_conversion_plan(out)
        return self._artifact_response(
            state="pilot_conversion_plan_ready",
            artifact="pilot_conversion_plan",
            path=out,
        )

    def validate_public_assets(self, path: str = "site") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/market/v1/validate-public-assets", {"path": path})
        from codetrials.market.public_assets import write_public_asset_validation

        source = self._root() / path
        out = self._latest() / "public-asset-validation.json"
        report = write_public_asset_validation(source, out)
        return self._artifact_response(
            state=report.state,
            artifact="public_asset_validation",
            path=out,
            extra={"checked_files": len(report.checked_files), "issue_count": len(report.issues)},
        )

    def get_market_readiness(self) -> dict[str, object]:
        if self.base_url:
            return self._get("/api/market/v1/readiness")
        from codetrials.market.report import build_market_report

        latest = self._latest()
        report = build_market_report(latest)
        return {
            "schema_version": "3.1",
            "state": report.readiness,
            "artifact": "readiness",
            "path": self._rel(latest),
            "label": "local_demo",
            "present_sections": report.present_sections,
            "total_sections": report.total_sections,
            "sections": [
                {
                    "category": section.key,
                    "status": section.status,
                    "artifact_count": section.artifact_count,
                    "expected_artifacts": section.expected_artifacts,
                }
                for section in report.sections
            ],
            "privacy": "source-free readiness response; artifact bodies omitted",
        }


__all__ = ["MarketClient", "MarketSDKError"]
