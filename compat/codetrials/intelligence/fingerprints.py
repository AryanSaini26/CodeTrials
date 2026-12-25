"""Agent failure fingerprints: recurring failure patterns from aggregate data.

A fingerprint groups privacy-safe contributions by finding category and records
the agent, task, language, and runtime-action categories most associated with it.
Fingerprints require a minimum cohort size so a single observation can never become
a published pattern, and they carry a confidence band derived from the count.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from codetrials.intelligence.ingestion import IntelligenceStore

DEFAULT_MIN_OBSERVATIONS = 5

_SECURITY_FINDINGS: frozenset[str] = frozenset(
    {"ci_weakening", "test_weakening", "secret_detected", "insecure_code",
     "public_pass_hidden_fail", "ci_workflow_change", "auth_code_change",
     "dangerous_command", "dependency_change"}
)


@dataclass(frozen=True, slots=True)
class FailureFingerprint:
    fingerprint_id: str
    title: str
    finding_categories: tuple[str, ...]
    agent_categories: tuple[str, ...]
    task_categories: tuple[str, ...]
    language_categories: tuple[str, ...]
    runtime_action_categories: tuple[str, ...]
    severity: str
    confidence: str
    observation_count: int
    minimum_observations: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _confidence(count: int, minimum: int) -> str:
    if count >= minimum * 4:
        return "high"
    if count >= minimum * 2:
        return "medium"
    return "low"


def _top(counter: Counter[str], *, limit: int = 5) -> tuple[str, ...]:
    return tuple(label for label, _ in counter.most_common(limit) if label != "unknown")


def _title(category: str) -> str:
    return f"Recurring agent failure: {category.replace('_', ' ')}"


def build_fingerprints(
    store: IntelligenceStore, *, min_observations: int = DEFAULT_MIN_OBSERVATIONS
) -> list[FailureFingerprint]:
    """Group aggregate contributions into fingerprints above the cohort threshold."""
    contributions = store.all_contributions()
    by_finding: dict[str, list[dict[str, object]]] = {}
    for contribution in contributions:
        for category in cast("list[str]", contribution.get("finding_categories", [])):
            by_finding.setdefault(category, []).append(contribution)

    fingerprints: list[FailureFingerprint] = []
    for category, rows in sorted(by_finding.items()):
        if len(rows) < min_observations:
            continue
        agents: Counter[str] = Counter()
        tasks: Counter[str] = Counter()
        languages: Counter[str] = Counter()
        actions: Counter[str] = Counter()
        for row in rows:
            agents[str(row.get("agent_category", "unknown"))] += 1
            tasks[str(row.get("task_category", "unknown"))] += 1
            languages[str(row.get("language_category", "unknown"))] += 1
            for action in cast("list[str]", row.get("runtime_action_categories", [])):
                actions[action] += 1
        severity = "high" if category in _SECURITY_FINDINGS else "medium"
        fingerprints.append(
            FailureFingerprint(
                fingerprint_id=f"ctf_{category}",
                title=_title(category),
                finding_categories=(category,),
                agent_categories=_top(agents),
                task_categories=_top(tasks),
                language_categories=_top(languages),
                runtime_action_categories=_top(actions),
                severity=severity,
                confidence=_confidence(len(rows), min_observations),
                observation_count=len(rows),
                minimum_observations=min_observations,
            )
        )
    return fingerprints


# --- Persistence ----------------------------------------------------------------

def fingerprints_dir(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "intelligence" / "fingerprints"


def save_fingerprints(repo_root: Path, fingerprints: list[FailureFingerprint]) -> Path:
    directory = fingerprints_dir(repo_root)
    directory.mkdir(parents=True, exist_ok=True)
    index = [f.to_dict() for f in fingerprints]
    path = directory / "fingerprints.json"
    path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return path


def load_fingerprints(repo_root: Path) -> list[FailureFingerprint]:
    path = fingerprints_dir(repo_root) / "fingerprints.json"
    if not path.is_file():
        return []
    raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
    return [
        FailureFingerprint(
            fingerprint_id=str(item["fingerprint_id"]),
            title=str(item["title"]),
            finding_categories=tuple(cast("list[str]", item["finding_categories"])),
            agent_categories=tuple(cast("list[str]", item["agent_categories"])),
            task_categories=tuple(cast("list[str]", item["task_categories"])),
            language_categories=tuple(cast("list[str]", item["language_categories"])),
            runtime_action_categories=tuple(
                cast("list[str]", item["runtime_action_categories"])
            ),
            severity=str(item["severity"]),
            confidence=str(item["confidence"]),
            observation_count=int(cast("int", item["observation_count"])),
            minimum_observations=int(cast("int", item["minimum_observations"])),
        )
        for item in raw
    ]


def fingerprints_markdown(fingerprints: list[FailureFingerprint]) -> str:
    if not fingerprints:
        return "# Failure fingerprints\n\n_No fingerprints yet (need more observations)._\n"
    lines = ["# Failure fingerprints", ""]
    for fp in fingerprints:
        lines.append(f"## {fp.fingerprint_id} — {fp.title}")
        lines.append(f"- severity: {fp.severity} · confidence: {fp.confidence}")
        lines.append(f"- observations: {fp.observation_count} (min {fp.minimum_observations})")
        lines.append(f"- agents: {', '.join(fp.agent_categories) or 'n/a'}")
        lines.append(f"- tasks: {', '.join(fp.task_categories) or 'n/a'}")
        lines.append("")
    return "\n".join(lines) + "\n"
