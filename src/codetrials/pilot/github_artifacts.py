"""GitHub-native artifacts for Production Pilot Runtime status."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from codetrials.pilot.health import build_health
from codetrials.pilot.proof import verify_pilot_proof
from codetrials.pilot.runtime_store import pilot_latest, public_safe

PilotGithubState = Literal["pass", "warn", "fail"]


@dataclass(frozen=True, slots=True)
class PilotGithubSummary:
    state: PilotGithubState
    health_state: str
    blocking_count: int
    advisory_count: int
    proof_valid: bool
    proof_status: str
    next_step: str

    def to_dict(self) -> dict[str, object]:
        return {
            "state": self.state,
            "health_state": self.health_state,
            "blocking_count": self.blocking_count,
            "advisory_count": self.advisory_count,
            "proof_valid": self.proof_valid,
            "proof_status": self.proof_status,
            "next_step": self.next_step,
        }


def build_github_summary(repo_root: Path) -> PilotGithubSummary:
    health = build_health(repo_root)
    proof_path = pilot_latest(repo_root) / "pilot-proof.json"
    proof_valid = False
    proof_status = "missing"
    if proof_path.is_file():
        try:
            payload_obj: object = json.loads(proof_path.read_text(encoding="utf-8"))
            pending = False
            if isinstance(payload_obj, dict):
                payload = cast(dict[str, object], payload_obj)
                pending = payload.get("state") == "pending"
            if pending:
                proof_status = "missing"
            else:
                proof_result = verify_pilot_proof(repo_root, proof_path)
                proof_valid = proof_result["valid"] is True
                proof_status = "valid" if proof_valid else "invalid"
        except (OSError, ValueError, json.JSONDecodeError):
            proof_status = "invalid"
    blocking = len(health.blocking_issues)
    advisory = len(health.advisory_issues)
    if blocking or proof_status == "invalid":
        state: PilotGithubState = "fail"
    elif advisory or not proof_valid:
        state = "warn"
    else:
        state = "pass"
    if state == "pass":
        next_step = "Pilot runtime is ready for design-partner review."
    elif blocking:
        next_step = f"Fix blocking setup issue: {health.blocking_issues[0].component}."
    elif proof_status != "valid":
        next_step = "Generate and verify `codetrials pilot proof latest`."
    else:
        next_step = "Complete advisory telemetry/feed/report gaps."
    summary = PilotGithubSummary(
        state=state,
        health_state=health.state,
        blocking_count=blocking,
        advisory_count=advisory,
        proof_valid=proof_valid,
        proof_status=proof_status,
        next_step=next_step,
    )
    if not public_safe(summary.to_dict()):  # pragma: no cover - defensive
        raise ValueError("pilot GitHub summary contains forbidden private fields")
    return summary


def render_pr_comment(summary: PilotGithubSummary) -> str:
    icon = {"pass": "✅", "warn": "⚠️", "fail": "❌"}[summary.state]
    return (
        "## CodeTrials Production Pilot Runtime\n\n"
        f"{icon} **Pilot status: {summary.state.upper()}**\n\n"
        f"- Health: `{summary.health_state}`\n"
        f"- Blocking issues: `{summary.blocking_count}`\n"
        f"- Advisory issues: `{summary.advisory_count}`\n"
        f"- Proof: `{summary.proof_status}`\n\n"
        f"**Next step:** {summary.next_step}\n\n"
        "This comment is source-free: it contains only states, counts, and proof status.\n"
    )


def render_issue_comment(summary: PilotGithubSummary) -> str:
    return (
        "## Pilot readiness update\n\n"
        f"State: **{summary.state}**\n\n"
        f"Health is `{summary.health_state}` with {summary.blocking_count} blocking and "
        f"{summary.advisory_count} advisory issue(s). Proof status: `{summary.proof_status}`.\n\n"
        f"Next: {summary.next_step}\n"
    )


def build_check_payload(summary: PilotGithubSummary) -> dict[str, object]:
    conclusion = {"pass": "success", "warn": "neutral", "fail": "failure"}[summary.state]
    payload: dict[str, object] = {
        "name": "CodeTrials pilot",
        "status": "completed",
        "conclusion": conclusion,
        "state": summary.state,
        "output": {
            "title": f"Pilot status: {summary.state}",
            "summary": (
                f"health={summary.health_state}; blocking={summary.blocking_count}; "
                f"advisory={summary.advisory_count}; proof={summary.proof_status}"
            ),
            "text": summary.next_step,
        },
    }
    if not public_safe(payload):  # pragma: no cover - defensive
        raise ValueError("pilot check payload contains forbidden private fields")
    return payload


def write_pr_comment(repo_root: Path, out: Path) -> PilotGithubSummary:
    summary = build_github_summary(repo_root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_pr_comment(summary), encoding="utf-8")
    return summary


def write_issue_comment(repo_root: Path, out: Path) -> PilotGithubSummary:
    summary = build_github_summary(repo_root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_issue_comment(summary), encoding="utf-8")
    return summary


def write_check(repo_root: Path, out: Path) -> dict[str, object]:
    payload = build_check_payload(build_github_summary(repo_root))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def load_check(path: Path) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("pilot check payload must be a JSON object")
    return cast(dict[str, object], payload_obj)
