from __future__ import annotations

import json
import subprocess
from pathlib import Path

from codetrials.control_plane import (
    build_inventory,
    dedup,
    detect_agent,
    discover_local_git,
    discover_slack_export,
    inventory_report_markdown,
    load_discovery,
    write_discovery,
)


def test_detect_agent_from_branch() -> None:
    detection = detect_agent(branch="claude/fix-auth-bug")
    assert detection.is_agent
    assert detection.agent_name == "claude-code"
    assert detection.agent_vendor == "anthropic"
    assert detection.evidence


def test_detect_agent_from_coauthor_trailer() -> None:
    detection = detect_agent(
        author="dev <dev@example.com>",
        body="Fix bug\n\nCo-Authored-By: Claude <noreply@anthropic.com>",
    )
    assert detection.is_agent
    assert detection.agent_vendor == "anthropic"


def test_unknown_agent_not_dropped() -> None:
    detection = detect_agent(labels=("ai-generated",))
    assert detection.is_agent
    assert detection.agent_name == "unknown_agent"


def test_human_commit_is_low_confidence() -> None:
    detection = detect_agent(author="Jane <jane@example.com>", title="Refactor utils")
    assert detection.is_agent is False


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def test_discover_local_git(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "claude@anthropic.com")
    _git(tmp_path, "config", "user.name", "claude-code")
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-m", "Fix auth\n\nCo-Authored-By: Claude <noreply@anthropic.com>")
    activities = discover_local_git(tmp_path, since="365d")
    assert any(a.activity_type == "commit" and a.agent_name == "claude-code" for a in activities)


def test_discover_slack_export(tmp_path: Path) -> None:
    export = tmp_path / "slack.json"
    export.write_text(
        json.dumps(
            {"messages": [
                {"user": "U1", "text": "hey @claude please fix the auth bug", "ts": "1.1"},
                {"user": "U2", "text": "lunch?", "ts": "2.2"},
            ]}
        ),
        encoding="utf-8",
    )
    activities = discover_slack_export(export)
    assert len(activities) == 1
    assert activities[0].agent_vendor == "anthropic"


def test_dedup_keeps_highest_confidence(tmp_path: Path) -> None:
    export = tmp_path / "s.json"
    export.write_text(
        json.dumps({"messages": [{"user": "claude", "text": "fix", "ts": "1"}]}), encoding="utf-8"
    )
    found = discover_slack_export(export) + discover_slack_export(export)
    assert len(dedup(found)) == 1


def test_write_and_load_roundtrip(tmp_path: Path) -> None:
    export = tmp_path / "s.json"
    export.write_text(
        json.dumps({"messages": [{"user": "codex", "text": "fix", "ts": "1"}]}), encoding="utf-8"
    )
    activities = discover_slack_export(export)
    out = write_discovery(activities, tmp_path / "disc.json")
    loaded = load_discovery(out)
    assert len(loaded) == len(activities)
    assert loaded[0].agent_name == activities[0].agent_name


def test_build_inventory(tmp_path: Path) -> None:
    export = tmp_path / "s.json"
    export.write_text(
        json.dumps({"messages": [
            {"user": "claude", "text": "fix auth", "ts": "1"},
            {"user": "codex", "text": "fix bug", "ts": "2"},
        ]}),
        encoding="utf-8",
    )
    entries = build_inventory(discover_slack_export(export))
    names = {e.agent_name for e in entries}
    assert "claude-code" in names
    assert "codex" in names
    report = inventory_report_markdown(entries)
    assert "agent inventory" in report.lower()
