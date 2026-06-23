"""Canonical minimal-permission GitHub Actions workflow generation."""

from __future__ import annotations

from pathlib import Path


def render_github_actions() -> str:
    return """name: CodeTrials

on:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  codetrials:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
        with:
          python-version: "3.12"
          enable-cache: true
      - name: Install locked environment
        run: uv sync --frozen --all-groups
      - name: Run traced agent comparison
        id: evaluation
        continue-on-error: true
        run: >-
          uv run codetrials run examples/suites/multi-agent-suite.yaml
          --attempts 3 --trace
      - name: Generate PR-ready Markdown
        if: always()
        run: uv run codetrials github-comment latest --out github-comment.md
      - name: Upload CodeTrials evidence
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: codetrials-reports
          path: |
            .codetrials/runs
            github-comment.md
          if-no-files-found: warn
      - name: Enforce evaluation gate
        if: always() && steps.evaluation.outcome == 'failure'
        run: exit 1
"""


def write_github_actions(path: Path, *, force: bool = False) -> Path:
    destination = path.resolve()
    if destination.exists() and not force:
        raise FileExistsError(f"refusing to overwrite existing workflow: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render_github_actions(), encoding="utf-8")
    return destination
