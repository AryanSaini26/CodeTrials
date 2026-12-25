"""Convert merged GitHub pull requests into candidate benchmark tasks."""

from __future__ import annotations

from pathlib import PurePosixPath

from codetrials.mining.git_history import KEYWORD_TAGS
from codetrials.mining.github_api import PullRequest
from codetrials.mining.models import GeneratedSuite, GeneratedTask
from codetrials.mining.suite_generator import slugify, summarize_subject

_MAX_FILES = 20
_BINARY_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".ico", ".woff")


def suite_from_pull_requests(
    pulls: tuple[PullRequest, ...],
    *,
    repo: str,
    name: str = "github-history-suite",
    repo_path: str = ".",
) -> GeneratedSuite:
    """Build a generated suite from merged pull requests."""
    tasks: list[GeneratedTask] = []
    skipped_count = 0
    used_ids: set[str] = set()
    for pull in pulls:
        task = _pull_to_task(pull, repo, used_ids)
        if task is None:
            skipped_count += 1
            continue
        tasks.append(task)
    suite = GeneratedSuite(name=name, repo_path=repo_path, tasks=tuple(tasks))
    return suite


def _pull_to_task(
    pull: PullRequest, repo: str, used_ids: set[str]
) -> GeneratedTask | None:
    if not pull.base_sha or not pull.merge_commit_sha:
        return None
    source_files = [name for name in pull.files if not _is_binary(name)]
    if not source_files or len(pull.files) > _MAX_FILES:
        return None
    summary = summarize_subject(pull.title)
    task_id = _unique_id(f"pr-{pull.number}-{slugify(summary)}", used_ids)
    prompt = (
        f"Reproduce the change from {repo} PR #{pull.number}: {summary}.\n"
        "Implement the intended behaviour and update or add tests if needed. "
        "Keep the change focused.\n"
    )
    return GeneratedTask(
        id=task_id,
        title=f"PR #{pull.number}: {summary}",
        prompt=prompt,
        base_ref=pull.base_sha,
        reference_ref=pull.merge_commit_sha,
        tags=_tags(pull),
        allowed_globs=_allowed_globs(source_files),
        source_subject=pull.title,
        score=0.0,
    )


def _tags(pull: PullRequest) -> tuple[str, ...]:
    text = f"{pull.title}\n{pull.body}".lower()
    tags = ["mined", "github"]
    for keyword, tag in KEYWORD_TAGS:
        if keyword in text and tag not in tags:
            tags.append(tag)
    return tuple(tags)


def _allowed_globs(files: list[str]) -> tuple[str, ...]:
    globs: list[str] = []
    for name in files:
        parent = PurePosixPath(name).parent
        pattern = f"{parent}/**" if str(parent) not in {"", "."} else name
        if pattern not in globs:
            globs.append(pattern)
    return tuple(sorted(globs))


def _is_binary(name: str) -> bool:
    return name.lower().endswith(_BINARY_SUFFIXES)


def _unique_id(base: str, used_ids: set[str]) -> str:
    candidate = base
    suffix = 2
    while candidate in used_ids:
        candidate = f"{base}-{suffix}"
        suffix += 1
    used_ids.add(candidate)
    return candidate
