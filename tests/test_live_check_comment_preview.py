# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 7: v3.4 live GitHub check and PR comment preview/publish scaffolds."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.change.common import find_forbidden_keys
from codetrials.cli import app
from codetrials.live.assurance import run_assurance, write_assurance
from codetrials.live.checks import publish_check, render_check_preview
from codetrials.live.comments import publish_pr_comment, render_pr_comment
from codetrials.live.events import normalize_payload
from codetrials.risk import scan_and_redact
from tests.git_helpers import create_repository

runner = CliRunner()


def _event(tmp_path: Path) -> Path:
    normalized = normalize_payload(
        {
            "action": "opened",
            "installation": {"id": 1001},
            "repository": {"id": 2002, "private": True},
            "pull_request": {"id": 3003},
            "sender": {"type": "Bot"},
            "changed_files": 2,
        },
        event="pull_request",
        delivery_id="delivery-check-comment",
    )
    path = tmp_path / "normalized-event.json"
    path.write_text(json.dumps(normalized), encoding="utf-8")
    return path


def _scanner(tmp_path: Path, *, status: str = "passed", severity: str = "low") -> Path:
    path = tmp_path / f"scanner-{status}.json"
    path.write_text(
        json.dumps({
            "scanners": [
                {
                    "scanner": "semgrep",
                    "status": status,
                    "issue_count": 0 if status == "passed" else 2,
                    "highest_severity": severity,
                    "freshness": "fresh",
                    "scope": "incremental",
                    "blocking": "blocking" if status == "failed" else "advisory",
                }
            ]
        }),
        encoding="utf-8",
    )
    return path


def _assurance(
    tmp_path: Path,
    *,
    status: str = "passed",
    severity: str = "low",
) -> dict[str, object]:
    return run_assurance(event_path=_event(tmp_path), scanner_path=_scanner(
        tmp_path,
        status=status,
        severity=severity,
    ))


def test_live_check_preview_maps_recommendations_source_free(tmp_path: Path) -> None:
    expected = {
        "approve_with_evidence": "success",
        "require_human_review": "neutral",
        "block_until_fixed": "failure",
        "insufficient_evidence": "neutral",
    }
    assurance = _assurance(tmp_path)

    for recommendation, conclusion in expected.items():
        candidate = dict(assurance)
        candidate["recommendation"] = recommendation
        preview = render_check_preview(candidate)
        assert preview["conclusion"] == conclusion
        assert preview["state"] == "check_preview_ready"
        assert not find_forbidden_keys(preview)
        assert not scan_and_redact(json.dumps(preview, sort_keys=True), "check.json").matches


def test_live_check_publish_is_dry_run_confirm_gated_and_transportable(tmp_path: Path) -> None:
    assurance = _assurance(tmp_path)
    calls: list[dict[str, object]] = []

    dry_run = publish_check(assurance)
    confirm_required = publish_check(assurance, dry_run=False)
    published = publish_check(
        assurance,
        dry_run=False,
        confirm=True,
        transport=lambda payload: calls.append(payload) or {"ok": True},
    )

    assert dry_run["state"] == "check_publish_dry_run_ready"
    assert dry_run["external_call_attempted"] is False
    assert confirm_required["state"] == "check_publish_confirm_required"
    assert confirm_required["external_call_attempted"] is False
    assert published["state"] == "check_published"
    assert published["external_call_attempted"] is True
    assert len(calls) == 1
    assert not find_forbidden_keys(published)


def test_live_pr_comment_preview_sections_source_free(tmp_path: Path) -> None:
    comment = render_pr_comment(_assurance(tmp_path))

    for section in (
        "## CodeTrials Agentic Change Assurance",
        "### Why",
        "### Scanner evidence",
        "### Agent/tool/MCP context",
        "### Co-active change risk",
        "### Proof status",
        "### Privacy note",
        "### Limitations",
        "### Next action",
    ):
        assert section in comment
    assert "approve_with_evidence" in comment
    assert "source_code" not in comment
    assert "raw_diff" not in comment
    assert not scan_and_redact(comment, "comment.md").matches


def test_live_pr_comment_publish_is_dry_run_confirm_gated_and_transportable(
    tmp_path: Path,
) -> None:
    assurance = _assurance(tmp_path)
    calls: list[str] = []

    dry_run = publish_pr_comment(assurance)
    confirm_required = publish_pr_comment(assurance, dry_run=False)
    published = publish_pr_comment(
        assurance,
        dry_run=False,
        confirm=True,
        transport=lambda comment: calls.append(comment) or {"ok": True},
    )

    assert dry_run["state"] == "pr_comment_publish_dry_run_ready"
    assert dry_run["external_call_attempted"] is False
    assert confirm_required["state"] == "pr_comment_publish_confirm_required"
    assert confirm_required["external_call_attempted"] is False
    assert published["state"] == "pr_comment_published"
    assert published["external_call_attempted"] is True
    assert len(calls) == 1
    assert not find_forbidden_keys(published)


def test_live_check_comment_cli_preview_and_dry_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["live", "init"])
    assurance = _assurance(root)
    assurance_path = root / "assurance-run.json"
    write_assurance(assurance_path, assurance)

    check_preview = runner.invoke(
        app,
        [
            "live",
            "checks",
            "preview",
            "--from",
            str(assurance_path),
            "--out",
            str(root / "live-check-preview.json"),
        ],
    )
    check_publish = runner.invoke(
        app,
        [
            "live",
            "checks",
            "publish",
            "--from",
            str(assurance_path),
            "--dry-run",
            "--out",
            str(root / "live-check-publish.json"),
        ],
    )
    comment_preview = runner.invoke(
        app,
        [
            "live",
            "pr-comment",
            "preview",
            "--from",
            str(assurance_path),
            "--out",
            str(root / "live-pr-comment-preview.md"),
        ],
    )
    comment_publish = runner.invoke(
        app,
        [
            "live",
            "pr-comment",
            "publish",
            "--from",
            str(assurance_path),
            "--dry-run",
            "--out",
            str(root / "live-pr-comment-publish.json"),
        ],
    )

    assert check_preview.exit_code == 0, check_preview.output
    assert check_publish.exit_code == 0, check_publish.output
    assert comment_preview.exit_code == 0, comment_preview.output
    assert comment_publish.exit_code == 0, comment_publish.output
    latest = root / ".codetrials" / "live" / "latest"
    assert (latest / "live-check-preview.json").is_file()
    assert (latest / "live-check-publish.json").is_file()
    assert (latest / "live-pr-comment-preview.md").is_file()
    assert (latest / "live-pr-comment-publish.json").is_file()
    publish_payload = cast(
        "dict[str, object]",
        json.loads((root / "live-check-publish.json").read_text(encoding="utf-8")),
    )
    assert publish_payload["state"] == "check_publish_dry_run_ready"
