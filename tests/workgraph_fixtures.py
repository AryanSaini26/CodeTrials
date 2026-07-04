# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Shared, deterministic builders for WorkGraph tests (synthetic and public-safe)."""

from __future__ import annotations

from pathlib import Path

from codetrials.workgraph.graph import WorkGraph
from codetrials.workgraph.pipeline import WorkGraphArtifacts, compile_from_text, run_pipeline
from codetrials.workgraph.requirement import Requirement

_REPO_ROOT = Path(__file__).resolve().parents[1]

_TEXT: dict[str, str] = {
    "feature": "Implement a new backend API endpoint to list widgets",
    "payment": "Add organization-level billing usage limits with audit logs and an admin UI",
    "security": "Fix a security vulnerability where tokens leak through logs",
    "docs": "Update the getting started documentation and changelog",
    "fullstack": "Build a fullstack dashboard feature with backend API and frontend UI",
}


def requirement_text(kind: str = "feature") -> str:
    return _TEXT.get(kind, _TEXT["feature"])


def compiled(kind: str = "feature") -> tuple[Requirement, WorkGraph]:
    return compile_from_text(requirement_text(kind), source="fixture", repo_ref_hash="test")


def artifacts(kind: str = "feature") -> WorkGraphArtifacts:
    requirement, graph = compiled(kind)
    return run_pipeline(requirement, graph)
