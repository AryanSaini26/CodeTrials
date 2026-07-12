"""Batch 14: v3.4 live documentation coverage."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]

_DOCS: tuple[Path, ...] = (
    Path("docs/architecture/live-github-ci-pilot-bridge.md"),
    Path("docs/architecture/github-app-live-flow.md"),
    Path("docs/architecture/ci-assurance-bridge.md"),
    Path("docs/security/live-github-privacy-boundaries.md"),
    Path("docs/security/github-app-permissions.md"),
    Path("docs/demo/live-pilot-demo-script.md"),
    Path("docs/engineering/v3.4-live-github-ci-pilot-readiness.md"),
)

_REQUIRED_PHRASES: tuple[str, ...] = (
    "v3.3 Agentic Change Assurance",
    "source-free",
    "least-privilege",
    "dry-run by default",
    "--confirm",
    "fixtures",
    "mocks",
    "no raw payloads",
    "compliance",
    "customer",
    "revenue",
)


def test_live_docs_exist() -> None:
    for path in _DOCS:
        assert (_REPO / path).is_file(), path


def test_live_docs_cover_required_boundaries() -> None:
    corpus = "\n".join((_REPO / path).read_text(encoding="utf-8") for path in _DOCS)
    lowered = corpus.lower()

    for phrase in _REQUIRED_PHRASES:
        assert phrase.lower() in lowered, phrase
    assert "do not create a second assurance engine" in lowered
    assert "raw payloads are never persisted" in lowered
    assert "no live github api calls" in lowered
