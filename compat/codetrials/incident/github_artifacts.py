"""GitHub-native incident artifact generation.

These helpers generate PR comments, check-run payloads, and issue drafts. They
do not call the GitHub API; ``issue-create --confirm`` writes a managed local
draft artifact only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from codetrials.risk.secrets import scan_and_redact

COMMENT_MARKER = "<!-- codetrials-incident-forensics-comment:v1 -->"


class IncidentGitHubArtifactError(ValueError):
    """Raised when GitHub incident artifacts cannot be generated."""


@dataclass(frozen=True, slots=True)
class IncidentIssueDraft:
    title: str
    body: str
    labels: tuple[str, ...]
    dry_run: bool
    applied: bool
    artifact_path: str | None

    def to_dict(self) -> dict[str, object]:
        return {
            "title": self.title,
            "body": self.body,
            "labels": list(self.labels),
            "dry_run": self.dry_run,
            "applied": self.applied,
            "artifact_path": self.artifact_path,
        }


def render_incident_pr_comment(repo_root: Path, incident_id: str = "latest") -> str:
    summary = _summary(repo_root, incident_id)
    why = _why(summary)
    lines = [
        COMMENT_MARKER,
        "",
        "## CodeTrials Incident Forensics",
        "",
        f"**Incident decision:** {_decision_label(summary['decision'])}",
        "",
        f"**Failure mode:** {summary['failure_mode']}",
        f"**Confidence:** {summary['confidence']}",
        f"**Linked release:** {summary['linked_release']}",
        f"**Recovery:** {summary['recovery']}",
        f"**Follow-ups:** {summary['followups']}",
        "",
        "**Why**",
    ]
    lines.extend(f"- {_safe(item)}" for item in why)
    lines.extend(
        [
            "",
            "**Verification**",
            "Run:",
            "",
            "```bash",
            "codetrials incident proof verify .codetrials/incidents/latest/incident-proof.json",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def build_incident_pr_check(repo_root: Path, incident_id: str = "latest") -> dict[str, object]:
    summary = _summary(repo_root, incident_id)
    conclusion = "failure" if summary["decision"] == "incident_ai_change_likely" else "neutral"
    text = render_incident_pr_comment(repo_root, incident_id)
    return {
        "name": "CodeTrials Incident Forensics",
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": f"Incident forensics: {_decision_label(summary['decision'])}",
            "summary": (
                f"{summary['failure_mode']} · {summary['confidence']} confidence · "
                f"release {summary['linked_release']}"
            ),
            "text": text,
        },
        "annotations": [],
    }


def incident_pr_check_to_json(payload: dict[str, object]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def build_incident_issue_draft(
    repo_root: Path,
    incident_id: str = "latest",
    *,
    confirm: bool = False,
) -> IncidentIssueDraft:
    from codetrials.incident.store import incident_latest_dir

    summary = _summary(repo_root, incident_id)
    title = f"[CodeTrials] Incident follow-up: {summary['failure_mode']}"
    body = render_incident_pr_comment(repo_root, incident_id)
    labels = (
        "codetrials",
        "incident-forensics",
        "ai-change-likely"
        if summary["decision"] == "incident_ai_change_likely"
        else "incident-review",
    )
    artifact_path = incident_latest_dir(repo_root) / "github-issue.json"
    draft = IncidentIssueDraft(
        title=_safe(title),
        body=body,
        labels=labels,
        dry_run=not confirm,
        applied=confirm,
        artifact_path=str(artifact_path) if confirm else None,
    )
    if confirm:
        artifact_path.write_text(
            json.dumps(draft.to_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return draft


def issue_draft_to_json(draft: IncidentIssueDraft) -> str:
    return json.dumps(draft.to_dict(), indent=2, sort_keys=True) + "\n"


def _summary(repo_root: Path, incident_id: str) -> dict[str, str]:
    from codetrials.incident.store import (
        load_attribution,
        load_failure_classification,
        load_followups,
        load_recovery_plan,
        load_recovery_verification,
        load_release_linkage,
    )

    try:
        attribution = load_attribution(repo_root, incident_id)
        classification = load_failure_classification(repo_root, incident_id)
        linkage = load_release_linkage(repo_root, incident_id)
    except (OSError, ValueError) as error:
        raise IncidentGitHubArtifactError(
            f"incident attribution, classification, and release linkage are required: {error}"
        ) from error
    try:
        recovery_plan = load_recovery_plan(repo_root, incident_id)
    except (OSError, ValueError):
        recovery_plan = None
    try:
        recovery_verification = load_recovery_verification(repo_root, incident_id)
    except (OSError, ValueError):
        recovery_verification = None
    try:
        followups = load_followups(repo_root, incident_id)
    except (OSError, ValueError):
        followups = None
    decision = (
        "incident_ai_change_likely"
        if attribution.classification in {"likely", "possible", "confirmed_by_fixture"}
        else f"incident_ai_change_{attribution.classification}"
    )
    recovery = (
        f"{recovery_plan.recommended_option} recommended"
        if recovery_plan is not None
        else "manual review required"
    )
    if recovery_verification is not None and recovery_verification.recovered:
        recovery = f"{recovery}; fixture recovery verified"
    return {
        "decision": _safe(decision),
        "failure_mode": _safe(classification.primary_category),
        "confidence": _safe(classification.confidence or attribution.confidence),
        "linked_release": _safe(linkage.linked_release_id or linkage.status),
        "recovery": _safe(recovery),
        "followups": _safe(
            f"{len(followups.tasks)} required" if followups is not None else "not generated"
        ),
    }


def _why(summary: dict[str, str]) -> tuple[str, ...]:
    reasons = [
        f"The incident is classified as {summary['failure_mode']} with "
        f"{summary['confidence']} confidence.",
        f"The incident is linked to release evidence {summary['linked_release']}.",
        f"Recovery status: {summary['recovery']}.",
        f"Follow-up status: {summary['followups']}.",
    ]
    if summary["decision"] == "incident_ai_change_likely":
        reasons.insert(0, "Evidence indicates an AI-generated change likely contributed.")
    return tuple(reasons)


def _decision_label(decision: str) -> str:
    labels = {
        "incident_ai_change_likely": "AI CHANGE LIKELY CONTRIBUTED",
        "incident_ai_change_unlikely": "AI CHANGE UNLIKELY",
        "incident_ai_change_insufficient_evidence": "INSUFFICIENT EVIDENCE",
    }
    return labels.get(decision, decision.replace("_", " ").upper())


def _safe(value: object) -> str:
    return scan_and_redact(str(value), "incident.github").text
