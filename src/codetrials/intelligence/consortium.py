"""Opt-in multi-company benchmark/intelligence consortium.

A consortium lets several organizations pool *aggregate buckets only* — never
company names, repo names, paths, source, prompts, diffs, or logs. Aggregation
enforces a minimum cohort size so no individual participant's data can be isolated,
and every public output contains only counts and category distributions.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.db import RunRepository
from codetrials.intelligence.contribution import build_contributions
from codetrials.intelligence.ingestion import org_hash
from codetrials.intelligence.schema import assert_valid


class ConsortiumError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ConsortiumAggregate:
    name: str
    participants: int
    min_cohort: int
    total_contributions: int
    finding_category_counts: dict[str, int]
    agent_category_counts: dict[str, int]
    policy_decision_counts: dict[str, int]
    generated_at: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def consortium_dir(repo_root: Path, name: str) -> Path:
    return repo_root / ".codetrials" / "intelligence" / "consortium" / name


def _participants_dir(repo_root: Path, name: str) -> Path:
    return consortium_dir(repo_root, name) / "participants"


def create_consortium(repo_root: Path, name: str, *, min_cohort: int = 5) -> Path:
    directory = consortium_dir(repo_root, name)
    _participants_dir(repo_root, name).mkdir(parents=True, exist_ok=True)
    config = directory / "config.json"
    config.write_text(
        json.dumps({"name": name, "min_cohort": min_cohort,
                    "created_at": datetime.now(UTC).isoformat()}, indent=2) + "\n",
        encoding="utf-8",
    )
    return directory


def contribute_consortium(
    repo_root: Path, name: str, history: RunRepository, *,
    org_id: str = "local", dry_run: bool = True,
) -> dict[str, object]:
    """Build this org's aggregate contribution for the consortium (dry-run by default)."""
    if not (consortium_dir(repo_root, name) / "config.json").is_file():
        raise ConsortiumError(f"consortium {name!r} does not exist; create it first")
    bundle = build_contributions(history)
    payload = bundle.to_payload()
    payload["org_hash"] = org_hash(org_id)
    if dry_run:
        return payload
    path = _participants_dir(repo_root, name) / f"{org_hash(org_id)}.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def _load_participants(repo_root: Path, name: str) -> list[dict[str, object]]:
    directory = _participants_dir(repo_root, name)
    if not directory.is_dir():
        return []
    payloads: list[dict[str, object]] = []
    for path in sorted(directory.glob("*.json")):
        payloads.append(cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8"))))
    return payloads


def aggregate_consortium(
    repo_root: Path, name: str, *, min_cohort: int = 5,
) -> ConsortiumAggregate:
    """Aggregate participant payloads, enforcing the minimum cohort size."""
    participants = _load_participants(repo_root, name)
    distinct_orgs = {str(p.get("org_hash", f"anon-{i}")) for i, p in enumerate(participants)}
    if len(distinct_orgs) < min_cohort:
        raise ConsortiumError(
            f"cohort too small: {len(distinct_orgs)} participant(s), need {min_cohort}"
        )
    finding_counts: dict[str, int] = {}
    agent_counts: dict[str, int] = {}
    decision_counts: dict[str, int] = {}
    total = 0
    for payload in participants:
        for contribution in cast("list[dict[str, object]]", payload.get("contributions", [])):
            # Re-validate each contribution to ensure only safe buckets are aggregated.
            assert_valid(contribution)
            total += 1
            for category in cast("list[str]", contribution.get("finding_categories", [])):
                finding_counts[category] = finding_counts.get(category, 0) + 1
            agent = str(contribution.get("agent_category", "unknown"))
            agent_counts[agent] = agent_counts.get(agent, 0) + 1
            decision = str(contribution.get("policy_decision", "unknown"))
            decision_counts[decision] = decision_counts.get(decision, 0) + 1

    return ConsortiumAggregate(
        name=name, participants=len(distinct_orgs), min_cohort=min_cohort,
        total_contributions=total, finding_category_counts=finding_counts,
        agent_category_counts=agent_counts, policy_decision_counts=decision_counts,
        generated_at=datetime.now(UTC).isoformat(),
    )


def consortium_report_markdown(aggregate: ConsortiumAggregate) -> str:
    def _counts(counts: dict[str, int]) -> str:
        if not counts:
            return "  _none_"
        return "\n".join(f"  - {k}: {v}" for k, v in sorted(counts.items()))

    return (
        f"# Consortium report — {aggregate.name}\n\n"
        f"_Aggregate-only. {aggregate.participants} participant(s) "
        f"(min cohort {aggregate.min_cohort}); no company names, repos, paths, or source._\n\n"
        f"- Total contributions: {aggregate.total_contributions}\n\n"
        f"## Finding categories\n{_counts(aggregate.finding_category_counts)}\n\n"
        f"## Agent categories\n{_counts(aggregate.agent_category_counts)}\n\n"
        f"## Policy decisions\n{_counts(aggregate.policy_decision_counts)}\n\n"
        "_Limitation: aggregate buckets only; not a per-company benchmark._\n"
    )
