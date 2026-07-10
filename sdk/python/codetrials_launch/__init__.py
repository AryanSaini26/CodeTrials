"""CodeTrials Launch Kit SDK (Python).

The Launch SDK drives the local-first design-partner workflow through either
in-process local helpers (`repo_root`) or the `/api/launch/v1/*` API (`base_url`).
Responses are source-free summaries: artifact paths, hashes, labels, buckets,
states, and counts. Raw source, prompts, logs, diffs, repo names, URLs, emails,
secrets, and private buyer data are not returned.
"""

from __future__ import annotations

import json
import urllib.request
from hashlib import sha256
from pathlib import Path
from typing import cast


class LaunchSDKError(RuntimeError):
    """Raised when a Launch SDK operation cannot complete safely."""


class LaunchClient:
    """Thin client for the CodeTrials Launch Kit."""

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
            raise LaunchSDKError("base_url is required for remote launch API calls")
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
            raise LaunchSDKError(f"GET {path} did not return a JSON object")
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
            raise LaunchSDKError(f"POST {path} did not return a JSON object")
        return cast("dict[str, object]", result)

    def _root(self) -> Path:
        if self.repo_root is None:
            raise LaunchSDKError("repo_root is required for local launch SDK operations")
        return self.repo_root

    def _latest(self) -> Path:
        from codetrials.launch.runtime_store import init_launch_layout

        return init_launch_layout(self._root())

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
            "schema_version": "3.0",
            "state": state,
            "artifact": artifact,
            "path": self._rel(path),
            "label": "local_demo",
            "privacy": "source-free SDK response; private artifact contents omitted",
        }
        if path.is_file():
            content = path.read_bytes()
            payload["sha256"] = sha256(content).hexdigest()
            payload["size_bytes"] = len(content)
        if extra:
            payload.update(extra)
        return payload

    def create_launch_intake(self, profile: str = "appsec") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/intake", {"profile": profile})
        from codetrials.launch.intake import create_intake, write_intake

        out = self._latest() / "intake.json"
        intake = create_intake(profile)
        write_intake(out, intake)
        return self._artifact_response(
            state="intake_created",
            artifact="intake",
            path=out,
            extra={"intake": intake.model_dump(mode="json")},
        )

    def score_launch_intake(
        self,
        intake: dict[str, object] | None = None,
        *,
        profile: str = "appsec",
    ) -> dict[str, object]:
        if self.base_url:
            payload: dict[str, object] = {"profile": profile}
            if intake is not None:
                payload["intake"] = intake
            return self._post("/api/launch/v1/intake/score", payload)
        from codetrials.launch.intake import LaunchIntake, create_intake, load_intake
        from codetrials.launch.qualification import score_intake, write_qualification_score

        if intake is not None:
            model = LaunchIntake.model_validate(intake)
        else:
            try:
                model = load_intake(self._latest() / "intake.json")
            except ValueError:
                model = create_intake(profile)
        score = score_intake(model)
        out = self._latest() / "qualification-score.json"
        write_qualification_score(out, score)
        return self._artifact_response(
            state=f"lead_{score.outcome}",
            artifact="qualification_score",
            path=out,
            extra={"score": score.model_dump(mode="json")},
        )

    def generate_launch_scope(self, profile: str = "github-mcp-ci") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/scope", {"profile": profile})
        from codetrials.launch.scope import write_scope

        out = self._latest() / "pilot-scope.md"
        write_scope(out, profile)
        return self._artifact_response(state="pilot_scope_ready", artifact="scope", path=out)

    def generate_mutual_action_plan(self, profile: str = "14-day") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/map", {"profile": profile})
        from codetrials.launch.mutual_action_plan import write_map

        latest = self._latest()
        out = latest / "mutual-action-plan.md"
        scope = latest / "pilot-scope.md"
        write_map(out, profile=profile, scope_path=scope if scope.is_file() else None)
        return self._artifact_response(
            state="mutual_action_plan_ready",
            artifact="map",
            path=out,
        )

    def generate_success_criteria(self, profile: str = "github-mcp-ci") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/success-criteria", {"profile": profile})
        from codetrials.launch.success_criteria import (
            generate_success_criteria,
            write_success_criteria,
        )

        out = self._latest() / "success-criteria.json"
        document = generate_success_criteria(profile)
        write_success_criteria(out, profile)
        return self._artifact_response(
            state="success_criteria_ready",
            artifact="success_criteria",
            path=out,
            extra={"success_criteria": document.to_dict()},
        )

    def build_launch_assessment(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/assessment")
        from codetrials.launch.assessment import build_assessment_package, write_executive_summary

        latest = self._latest()
        out = latest / "assessment"
        package = build_assessment_package(self._root() / ".codetrials", out)
        summary_path = write_executive_summary(out, out / "executive-summary.md")
        return self._artifact_response(
            state="assessment_package_ready",
            artifact="assessment",
            path=out / "manifest.json",
            extra={
                "section_count": len(package.sections),
                "warning_count": len(package.warnings),
                "executive_summary_path": self._rel(summary_path),
            },
        )

    def generate_launch_proposal(self, tier: str = "design-partner") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/proposal", {"tier": tier})
        from codetrials.launch.proposal import write_proposal

        filename = "paid-assessment-proposal.md" if tier == "paid-assessment" else "proposal.md"
        out = self._latest() / filename
        write_proposal(out, tier)
        return self._artifact_response(
            state="proposal_ready",
            artifact="proposal",
            path=out,
            extra={"tier": tier},
        )

    def generate_launch_email(self, persona: str = "appsec") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/outreach/email", {"persona": persona})
        from codetrials.launch.outreach import generate_email, write_email

        out = self._latest() / "outreach" / f"{persona}-email.md"
        email = generate_email(persona)
        write_email(out, persona)
        return self._artifact_response(
            state="outreach_ready",
            artifact="outreach_email",
            path=out,
            extra={"persona": email.persona_id, "subject": email.subject},
        )

    def generate_launch_linkedin(self, persona: str = "appsec") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/outreach/linkedin", {"persona": persona})
        from codetrials.launch.outreach import generate_linkedin, write_linkedin

        out = self._latest() / "outreach" / f"{persona}-linkedin.md"
        message = generate_linkedin(persona)
        write_linkedin(out, persona)
        return self._artifact_response(
            state="outreach_ready",
            artifact="outreach_linkedin",
            path=out,
            extra={"persona": message.key, "kind": message.kind},
        )

    def generate_pilot_summary(self) -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/pilot-summary")
        from codetrials.launch.pilot_summary import generate_pilot_summary, write_pilot_summary

        latest = self._latest()
        source = latest / "assessment"
        out = latest / "pilot-summary.md"
        summary = generate_pilot_summary(source)
        write_pilot_summary(source, out)
        return self._artifact_response(
            state="pilot_summary_ready",
            artifact="pilot_summary",
            path=out,
            extra={
                "strength": summary.strength,
                "present_count": summary.present_count,
                "total_sections": summary.total_sections,
                "warning_count": summary.warning_count,
            },
        )

    def draft_case_study(self, label: str = "local_demo") -> dict[str, object]:
        if self.base_url:
            return self._post("/api/launch/v1/case-study", {"label": label})
        from codetrials.launch.case_study import generate_case_study_draft, write_case_study_draft

        latest = self._latest()
        source = latest / "pilot-summary.md"
        out = latest / "case-study-draft.md"
        draft = generate_case_study_draft(source, label)
        write_case_study_draft(source, out, label)
        return self._artifact_response(
            state="case_study_draft_ready",
            artifact="case_study",
            path=out,
            extra={
                "label": draft.label,
                "source_available": draft.source_available,
                "evidence_strength": draft.evidence_strength,
            },
        )

    def get_launch_readiness(self) -> dict[str, object]:
        if self.base_url:
            return self._get("/api/launch/v1/readiness")
        from codetrials.launch.report import build_launch_report

        latest = self._latest()
        report = build_launch_report(latest)
        return {
            "schema_version": "3.0",
            "state": report.readiness,
            "artifact": "readiness",
            "path": self._rel(latest),
            "label": "local_demo",
            "present_count": report.present_count,
            "total_count": report.total_count,
            "statuses": [
                {"category": category, "status": status}
                for category, status in report.statuses
            ],
            "privacy": "source-free readiness response; artifact contents omitted",
        }


__all__ = ["LaunchClient", "LaunchSDKError"]
