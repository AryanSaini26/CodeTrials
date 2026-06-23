"""Generate candidate benchmark tasks from real Git history."""

from codetrials.mining.git_history import (
    GitHistoryError,
    mine_commits,
    parse_commit_range,
    parse_since,
)
from codetrials.mining.models import (
    CommitCandidate,
    FileChange,
    GeneratedSuite,
    GeneratedTask,
)
from codetrials.mining.suite_generator import generate_suite, render_suite_yaml

__all__ = [
    "CommitCandidate",
    "FileChange",
    "GeneratedSuite",
    "GeneratedTask",
    "GitHistoryError",
    "generate_suite",
    "mine_commits",
    "parse_commit_range",
    "parse_since",
    "render_suite_yaml",
]
