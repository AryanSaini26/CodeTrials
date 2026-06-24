from __future__ import annotations

from pathlib import Path

from codetrials.ingest import (
    IngestStore,
    detect_agent_from_signals,
    detect_vendor,
    ingest_local_diff,
    ingest_trace,
    ingest_worktree,
    normalize_activity,
)
from tests.git_helpers import git

_DIFF = """\
diff --git a/src/app.py b/src/app.py
--- a/src/app.py
+++ b/src/app.py
@@ -1 +1,2 @@
 x = 1
+y = 2
"""


def test_detect_vendor() -> None:
    assert detect_vendor("claude-tag") == "anthropic"
    assert detect_vendor("codex") == "openai"
    assert detect_vendor("copilot") == "github"
    assert detect_vendor("mystery") is None


def test_detect_agent_from_signals() -> None:
    agent = detect_agent_from_signals(
        author="claude[bot]", branch="claude/fix", body=None, labels=()
    )
    assert agent == "claude"


def test_ingest_local_diff_and_normalize(tmp_path: Path) -> None:
    diff_file = tmp_path / "change.patch"
    diff_file.write_text(_DIFF, encoding="utf-8")
    store = IngestStore(tmp_path)
    item = ingest_local_diff(store, diff_path=diff_file, agent_name="claude-tag")
    assert item.source_type == "local-diff"
    assert item.agent_vendor == "anthropic"
    assert item.diff_path == "diff.patch"
    assert (store.work_dir(item.id) / "diff.patch").is_file()

    events = normalize_activity(store, item)
    file_events = [e for e in events if e.type == "file_written"]
    assert any(e.file_path == "src/app.py" for e in file_events)
    assert (store.work_dir(item.id) / "normalized.json").is_file()


def test_ingest_diff_redacts_secrets(tmp_path: Path) -> None:
    diff_file = tmp_path / "secret.patch"
    diff_file.write_text(
        "+++ b/config.py\n+AWS_KEY = 'AKIA1234567890ABCDEF'\n", encoding="utf-8"
    )
    store = IngestStore(tmp_path)
    item = ingest_local_diff(store, diff_path=diff_file, agent_name="codex")
    stored = (store.work_dir(item.id) / "diff.patch").read_text(encoding="utf-8")
    assert "AKIA1234567890ABCDEF" not in stored


def test_ingest_worktree(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "T")
    git(repo, "config", "user.email", "t@t.local")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "base")
    (repo / "a.py").write_text("x = 2\n", encoding="utf-8")

    store = IngestStore(tmp_path)
    item = ingest_worktree(store, path=repo, agent_name="cursor", base_ref="HEAD")
    assert item.source_type == "worktree"
    assert (store.work_dir(item.id) / "diff.patch").read_text(encoding="utf-8")


def test_activity_origin_distinguishes_observed_and_reported(tmp_path: Path) -> None:
    diff_file = tmp_path / "change.patch"
    diff_file.write_text(_DIFF, encoding="utf-8")
    store = IngestStore(tmp_path)
    item = ingest_local_diff(
        store, diff_path=diff_file, agent_name="codex", prompt_summary="fix it"
    )
    events = normalize_activity(store, item)
    by_type = {e.type: e for e in events}
    assert by_type["file_written"].origin == "observed"
    assert by_type["user_request"].origin == "reported"


def test_ingest_trace_and_store_roundtrip(tmp_path: Path) -> None:
    trace_file = tmp_path / "trace.jsonl"
    trace_file.write_text(
        '{"type": "tool_call", "tool": "git", "message": "commit"}\n'
        '{"type": "command_started", "message": "pytest"}\n',
        encoding="utf-8",
    )
    store = IngestStore(tmp_path)
    item = ingest_trace(store, trace_path=trace_file, agent_name="codex")
    events = normalize_activity(store, item)
    assert any(e.type == "tool_call" for e in events)
    assert store.get(item.id) is not None
    assert store.latest() is not None
    assert store.resolve("latest") is not None
