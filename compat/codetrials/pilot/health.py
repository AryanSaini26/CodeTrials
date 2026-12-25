"""Pilot health and readiness summaries for the Production Pilot Runtime."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from codetrials.pilot.event_store import verify_store
from codetrials.pilot.runtime_store import doctor, pilot_latest, public_safe, status_summary
from codetrials.pilot.telemetry_normalizer import load_normalized, validate_normalized

HealthState = Literal["ready", "degraded", "not_ready"]
CheckState = Literal["pass", "missing", "pending", "invalid"]
Severity = Literal["blocking", "advisory"]


@dataclass(frozen=True, slots=True)
class HealthCheck:
    name: str
    state: CheckState
    required: bool
    detail: str
    path: str

    @property
    def ok(self) -> bool:
        return self.state == "pass"

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "state": self.state,
            "required": self.required,
            "detail": self.detail,
            "path": self.path,
        }


@dataclass(frozen=True, slots=True)
class HealthIssue:
    severity: Severity
    component: str
    message: str
    path: str

    def to_dict(self) -> dict[str, object]:
        return {
            "severity": self.severity,
            "component": self.component,
            "message": self.message,
            "path": self.path,
        }


@dataclass(frozen=True, slots=True)
class PilotHealth:
    schema_version: str
    generated_at: str
    state: HealthState
    latest: str
    checks: tuple[HealthCheck, ...]
    blocking_issues: tuple[HealthIssue, ...]
    advisory_issues: tuple[HealthIssue, ...]
    summary: dict[str, object]
    public_safe_summary: str

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "generated_at": self.generated_at,
            "state": self.state,
            "latest": self.latest,
            "blocking_count": len(self.blocking_issues),
            "advisory_count": len(self.advisory_issues),
            "checks": [check.to_dict() for check in self.checks],
            "blocking_issues": [issue.to_dict() for issue in self.blocking_issues],
            "advisory_issues": [issue.to_dict() for issue in self.advisory_issues],
            "summary": self.summary,
            "public_safe_summary": self.public_safe_summary,
        }


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json_payload(path: Path) -> dict[str, object] | None:
    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    return cast(dict[str, object], payload)


def _pending_json(path: Path) -> bool:
    payload = _json_payload(path)
    if payload is None:
        return False
    state = str(payload.get("state", "")).lower()
    status = str(payload.get("status", "")).lower()
    return state == "pending" or status == "pending"


def _file_check(name: str, path: Path, *, required: bool, detail: str) -> HealthCheck:
    if not path.is_file():
        return HealthCheck(name, "missing", required, detail, str(path))
    if _pending_json(path) and not required:
        return HealthCheck(
            name,
            "pending",
            required,
            "placeholder exists; run the pilot step",
            str(path),
        )
    return HealthCheck(name, "pass", required, detail, str(path))


def _deployment_check(latest: Path) -> HealthCheck:
    required = (
        (latest / "pilot-config.yaml").is_file()
        and (latest / "privacy-policy.yaml").is_file()
        and (latest / "telemetry-schema.json").is_file()
    )
    state: CheckState = "pass" if required else "missing"
    return HealthCheck(
        "deployment bundle ready",
        state,
        True,
        "managed runtime config, privacy policy, and telemetry schema are present",
        str(latest),
    )


def _telemetry_check(latest: Path) -> HealthCheck:
    path = latest / "normalized-telemetry.json"
    if not path.is_file():
        return HealthCheck(
            "telemetry normalized",
            "missing",
            False,
            "run pilot telemetry normalize",
            str(path),
        )
    if _pending_json(path):
        return HealthCheck(
            "telemetry normalized",
            "pending",
            False,
            "placeholder exists; run pilot telemetry normalize",
            str(path),
        )
    try:
        errors = validate_normalized(load_normalized(path))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        return HealthCheck("telemetry normalized", "invalid", False, str(error), str(path))
    if errors:
        return HealthCheck("telemetry normalized", "invalid", False, "; ".join(errors), str(path))
    return HealthCheck(
        "telemetry normalized",
        "pass",
        False,
        "normalized source-free telemetry is valid",
        str(path),
    )


def _event_store_check(repo_root: Path, latest: Path) -> HealthCheck:
    candidates = (latest / "pilot-events.jsonl", repo_root / "pilot-events.jsonl")
    path = next((candidate for candidate in candidates if candidate.is_file()), candidates[0])
    if not path.is_file():
        return HealthCheck(
            "event store verified",
            "missing",
            False,
            "run pilot events store",
            str(path),
        )
    try:
        result = verify_store(path)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        return HealthCheck("event store verified", "invalid", False, str(error), str(path))
    if result.get("valid") is not True:
        errors = result.get("errors", [])
        detail = (
            "; ".join(str(error) for error in cast(list[object], errors))
            or "event store invalid"
        )
        return HealthCheck("event store verified", "invalid", False, detail, str(path))
    return HealthCheck(
        "event store verified",
        "pass",
        False,
        "hash chain and privacy checks pass",
        str(path),
    )


def _refresh_check(latest: Path) -> HealthCheck:
    path = latest / "refresh-result.json"
    if not path.is_file():
        return HealthCheck(
            "refresh complete",
            "missing",
            False,
            "run pilot refresh once",
            str(path),
        )
    payload = _json_payload(path)
    if payload is None:
        return HealthCheck(
            "refresh complete",
            "invalid",
            False,
            "refresh result is not valid JSON",
            str(path),
        )
    state = str(payload.get("state", "")).lower()
    if state == "pending":
        return HealthCheck(
            "refresh complete",
            "pending",
            False,
            "placeholder exists; run pilot refresh once",
            str(path),
        )
    if state not in {"refresh_complete", "refresh_warnings"}:
        return HealthCheck(
            "refresh complete",
            "invalid",
            False,
            f"unexpected refresh state: {state}",
            str(path),
        )
    return HealthCheck("refresh complete", "pass", False, f"refresh state: {state}", str(path))


def _any_ready(name: str, paths: tuple[Path, ...], *, detail: str) -> HealthCheck:
    for path in paths:
        if path.is_file():
            if _pending_json(path):
                return HealthCheck(
                    name,
                    "pending",
                    False,
                    "placeholder exists; generate the artifact",
                    str(path),
                )
            return HealthCheck(name, "pass", False, detail, str(path))
    return HealthCheck(name, "missing", False, detail, str(paths[0]))


def build_health(repo_root: Path) -> PilotHealth:
    """Build a public-safe health report for the current repository's pilot runtime."""
    latest = pilot_latest(repo_root)
    required = [
        _deployment_check(latest),
        _file_check(
            "GitHub App ready",
            latest / "github-app-manifest.json",
            required=True,
            detail="least-privilege manifest is present",
        ),
        _file_check(
            "webhook ready",
            latest / "webhook-state.json",
            required=True,
            detail="webhook receiver state is present",
        ),
        _file_check(
            "MCP sensor ready",
            latest / "mcp-sensor-config.json",
            required=True,
            detail="MCP observe/proxy sensor config is present",
        ),
        _file_check(
            "CI connector ready",
            latest / "ci-events.json",
            required=True,
            detail="CI connector fixture/evidence is present",
        ),
        _file_check(
            "privacy policy ready",
            latest / "privacy-policy.yaml",
            required=True,
            detail="source-free privacy policy is present",
        ),
    ]
    advisory = [
        _telemetry_check(latest),
        _event_store_check(repo_root, latest),
        _refresh_check(latest),
        _any_ready(
            "ADR feed ready",
            (
                repo_root / ".codetrials" / "adr" / "latest" / "pilot-telemetry.json",
                repo_root / "adr-pilot-feed.json",
                latest / "adr-pilot-feed.json",
            ),
            detail="ADR pilot projection/feed is present",
        ),
        _any_ready(
            "Trust feed ready",
            (
                repo_root / ".codetrials" / "trust" / "latest" / "evidence-index.json",
                repo_root / "trust-pilot-feed.json",
                latest / "trust-pilot-feed.json",
            ),
            detail="Trust pilot evidence/feed is present",
        ),
        _any_ready(
            "pilot proof valid",
            (latest / "pilot-proof.json", repo_root / "pilot-proof.json"),
            detail="pilot proof artifact is present",
        ),
    ]
    checks = tuple(required + advisory)
    blocking = tuple(
        HealthIssue("blocking", check.name, check.detail, check.path)
        for check in checks
        if check.required and not check.ok
    )
    advisories = tuple(
        HealthIssue("advisory", check.name, check.detail, check.path)
        for check in checks
        if not check.required and not check.ok
    )
    state: HealthState = "not_ready" if blocking else ("degraded" if advisories else "ready")
    summary = status_summary(repo_root)
    summary["doctor_state"] = doctor(repo_root)["state"]
    report = PilotHealth(
        schema_version="2.7",
        generated_at=_now(),
        state=state,
        latest=str(latest),
        checks=checks,
        blocking_issues=blocking,
        advisory_issues=advisories,
        summary=summary,
        public_safe_summary=(
            f"pilot health {state}: {len(blocking)} blocking issue(s), "
            f"{len(advisories)} advisory issue(s)"
        ),
    )
    if not public_safe(report.to_dict()):  # pragma: no cover - defensive
        raise ValueError("pilot health report contains forbidden private fields")
    return report


def health_json(report: PilotHealth) -> str:
    return json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n"


def write_health_json(report: PilotHealth, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(health_json(report), encoding="utf-8")


def render_readiness_summary(report: PilotHealth) -> str:
    lines = [
        "# Production Pilot Runtime readiness summary",
        "",
        f"State: **{report.state}**",
        "",
        report.public_safe_summary,
        "",
        "## Blocking issues",
        "",
    ]
    if report.blocking_issues:
        lines.extend(
            f"- **{issue.component}**: {issue.message} (`{issue.path}`)"
            for issue in report.blocking_issues
        )
    else:
        lines.append("- None.")
    lines.extend(["", "## Advisory issues", ""])
    if report.advisory_issues:
        lines.extend(
            f"- **{issue.component}**: {issue.message} (`{issue.path}`)"
            for issue in report.advisory_issues
        )
    else:
        lines.append("- None.")
    lines.extend(["", "## Health checks", ""])
    for check in report.checks:
        requirement = "blocking" if check.required else "advisory"
        lines.append(f"- {check.name}: {check.state} ({requirement}) — {check.detail}")
    lines.extend([
        "",
        "## Recommended next step",
        "",
        _recommended_next_step(report),
    ])
    return "\n".join(lines) + "\n"


def _recommended_next_step(report: PilotHealth) -> str:
    if report.blocking_issues:
        return "Fix the blocking setup issue(s), then rerun `codetrials pilot health`."
    if report.advisory_issues:
        return "Run telemetry normalization, event storage, refresh, and feed/proof generation."
    return "Pilot runtime is ready for a source-free design-partner pilot."


def write_readiness_summary(report: PilotHealth, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_readiness_summary(report), encoding="utf-8")
