# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Shared, deterministic evidence builders for rollout tests (synthetic and public-safe)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.rollout.evidence import CollectedEvidence, collect_evidence

_REPO_ROOT = Path(__file__).resolve().parents[1]


def load_histories() -> tuple[object, object, object]:
    base = _REPO_ROOT / "fixtures" / "rollout"
    pr = json.loads((base / "pr-history.json").read_text(encoding="utf-8"))
    rel = json.loads((base / "release-history.json").read_text(encoding="utf-8"))
    inc = json.loads((base / "incident-history.json").read_text(encoding="utf-8"))
    return pr, rel, inc


def org_evidence() -> CollectedEvidence:
    pr, rel, inc = load_histories()
    return collect_evidence(_REPO_ROOT, pr_history=pr, release_history=rel, incident_history=inc)


def empty_evidence() -> CollectedEvidence:
    return collect_evidence(_REPO_ROOT, extra_rows=[])


def scenario_evidence(scenario: str) -> CollectedEvidence:
    from codetrials.rollout.demo_fixture import build_demo_fixture

    return build_demo_fixture(scenario).evidence
