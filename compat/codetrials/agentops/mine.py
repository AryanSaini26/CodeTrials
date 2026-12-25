"""AgentOps task mining.

Thin wrappers over the existing CodeTrials mining machinery. ``mine_from_git`` reuses
``codetrials.mining.git_history.mine_commits``; ``mine_from_github_fixture`` reads a local,
public-safe GitHub-history fixture. Both reduce raw commit/PR data to public-safe
:class:`~codetrials.agentops.task.Task` objects (paths and text never survive into the output).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.agentops.classify import classify_task, extract_signals
from codetrials.agentops.store import repo_ref_hash
from codetrials.agentops.task import Task, build_task


class MineError(RuntimeError):
    pass


def mine_from_git(
    repo_root: Path,
    *,
    since: str | None = "180d",
    commit_range: str | None = None,
    limit: int = 30,
    classify: bool = False,
) -> list[Task]:
    """Mine tasks from local Git history via the existing commit miner."""
    from codetrials.mining.git_history import GitHistoryError, mine_commits

    try:
        candidates = mine_commits(
            repo_root, since=since, commit_range=commit_range, limit=limit
        )
    except GitHistoryError as error:
        raise MineError(str(error)) from error
    ref = repo_ref_hash(repo_root)
    tasks: list[Task] = []
    for candidate in candidates:
        paths = tuple(change.path for change in candidate.files)
        signals = extract_signals(
            paths,
            title=candidate.subject,
            total_lines=candidate.lines_changed,
        )
        task = build_task(
            source="git_history",
            intent_material=f"git:{candidate.sha}",
            repo_ref_hash=ref,
            signals=signals,
            raw_private_ref=candidate.sha[:16],
        )
        tasks.append(classify_task(task) if classify else task)
    return dedupe_tasks(tasks)


def mine_from_github_fixture(path: Path, *, repo_root: Path | None = None) -> list[Task]:
    """Mine tasks from a local GitHub-history fixture (public-safe by construction)."""
    if not path.is_file():
        raise MineError(f"github fixture not found: {path}")
    raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    ref = repo_ref_hash(repo_root) if repo_root is not None else str(raw.get("repo_ref_hash", ""))
    tasks: list[Task] = []
    for source_key, source_name in (("pull_requests", "github_pr"), ("issues", "github_issue")):
        for item in cast("list[dict[str, object]]", raw.get(source_key, [])):
            paths = tuple(str(p) for p in cast("list[object]", item.get("files", [])))
            labels = tuple(str(x) for x in cast("list[object]", item.get("labels", [])))
            title = str(item.get("title", ""))
            identifier = str(item.get("number", item.get("id", title)))
            signals = extract_signals(
                paths,
                title=title,
                labels=labels,
                total_lines=int(cast("int", item.get("lines_changed", 0))),
            )
            task = build_task(
                source=source_name,
                intent_material=f"{source_name}:{identifier}",
                repo_ref_hash=ref,
                signals=signals,
                raw_private_ref=str(identifier)[:16] if identifier else "",
            )
            tasks.append(task)
    return dedupe_tasks(tasks)


def task_from_issue_fixture(path: Path, *, repo_root: Path | None = None) -> Task:
    """Build and classify a single task from an issue/PR fixture."""
    if not path.is_file():
        raise MineError(f"issue fixture not found: {path}")
    item = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    paths = tuple(str(p) for p in cast("list[object]", item.get("files", [])))
    labels = tuple(str(x) for x in cast("list[object]", item.get("labels", [])))
    title = str(item.get("title", ""))
    identifier = str(item.get("id", item.get("number", title)))
    ref = repo_ref_hash(repo_root) if repo_root is not None else str(item.get("repo_ref_hash", ""))
    signals = extract_signals(
        paths, title=title, labels=labels,
        total_lines=int(cast("int", item.get("lines_changed", 0))),
    )
    source = str(item.get("source", "github_issue"))
    task = build_task(
        source=source if source in {"github_issue", "github_pr", "fixture", "manual"}
        else "github_issue",
        intent_material=f"{source}:{identifier}",
        repo_ref_hash=ref,
        signals=signals,
        raw_private_ref=str(identifier)[:16] if identifier else "",
    )
    return classify_task(task)


def dedupe_tasks(tasks: list[Task]) -> list[Task]:
    """Remove tasks with a duplicate intent hash, keeping first occurrence."""
    seen: set[str] = set()
    unique: list[Task] = []
    for task in tasks:
        if task.intent_hash in seen:
            continue
        seen.add(task.intent_hash)
        unique.append(task)
    return unique


def classify_tasks(tasks: list[Task]) -> list[Task]:
    return [classify_task(task) for task in tasks]
