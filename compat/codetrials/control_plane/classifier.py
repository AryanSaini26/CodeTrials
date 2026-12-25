"""Classify pull requests as human, agent, hybrid, or unknown — with evidence."""

from __future__ import annotations

from dataclasses import dataclass, field

from codetrials.control_plane.detection import detect_agent

PR_CLASSIFICATIONS = ("human", "agent", "hybrid", "unknown")


@dataclass(frozen=True, slots=True)
class PRClassification:
    classification: str
    agent_name: str | None
    confidence: float
    evidence: tuple[str, ...] = field(default_factory=tuple)


def classify_pr(
    *,
    author: str | None = None,
    branch: str | None = None,
    title: str | None = None,
    body: str | None = None,
    commit_authors: tuple[str, ...] = (),
    labels: tuple[str, ...] = (),
    comments: str | None = None,
    has_valid_attestation: bool = False,
    threshold: float = 0.5,
) -> PRClassification:
    detection = detect_agent(
        author=author,
        branch=branch,
        title=title,
        body=body,
        labels=labels,
        comments=comments,
        has_valid_attestation=has_valid_attestation,
    )
    evidence = list(detection.evidence)

    agent_commits = [a for a in commit_authors if detect_agent(author=a).is_agent]
    human_commits = [a for a in commit_authors if not detect_agent(author=a).is_agent]
    if agent_commits:
        evidence.append(f"{len(agent_commits)} agent-authored commit(s)")

    if detection.confidence >= threshold or agent_commits:
        if human_commits and (agent_commits or detection.confidence >= threshold):
            classification = "hybrid"
            evidence.append(f"{len(human_commits)} human-authored commit(s)")
        else:
            classification = "agent"
        return PRClassification(
            classification=classification,
            agent_name=detection.agent_name,
            confidence=max(detection.confidence, 0.6 if agent_commits else 0.0),
            evidence=tuple(evidence),
        )

    if detection.confidence <= 0.0 and not agent_commits:
        # Clear human signal: a named author, no agent markers anywhere.
        if author or commit_authors:
            return PRClassification("human", None, 1.0 - 0.0, ("no agent markers found",))
        return PRClassification("unknown", None, 0.0, ("insufficient signal",))

    return PRClassification(
        classification="unknown",
        agent_name=detection.agent_name if detection.agent_name != "unknown_agent" else None,
        confidence=round(detection.confidence, 4),
        evidence=tuple(evidence) or ("weak, ambiguous signal",),
    )


def classification_payload(pr_ref: str, result: PRClassification) -> dict[str, object]:
    return {
        "pr": pr_ref,
        "classification": result.classification,
        "agent_name": result.agent_name,
        "confidence": result.confidence,
        "evidence": list(result.evidence),
    }
