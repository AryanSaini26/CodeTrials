"""Generate candidate benchmark tasks from real Git history."""

from codetrials.mining.git_history import (
    GitHistoryError,
    mine_commits,
    parse_commit_range,
    parse_since,
)
from codetrials.mining.github_api import (
    GitHubError,
    PullRequest,
    fetch_merged_pull_requests,
)
from codetrials.mining.models import (
    CommitCandidate,
    FileChange,
    GeneratedSuite,
    GeneratedTask,
)
from codetrials.mining.pr_to_task import suite_from_pull_requests
from codetrials.mining.suite_generator import generate_suite, render_suite_yaml

__all__ = [
    "CommitCandidate",
    "FileChange",
    "GeneratedSuite",
    "GeneratedTask",
    "GitHistoryError",
    "GitHubError",
    "PullRequest",
    "fetch_merged_pull_requests",
    "generate_suite",
    "mine_commits",
    "parse_commit_range",
    "parse_since",
    "render_suite_yaml",
    "suite_from_pull_requests",
]
