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
from codetrials.mining.inspector import (
    InspectionReport,
    inspect_suite_document,
    promote_suite_document,
    quality_of_task,
)
from codetrials.mining.models import (
    CommitCandidate,
    FileChange,
    GeneratedSuite,
    GeneratedTask,
)
from codetrials.mining.pr_to_task import suite_from_pull_requests
from codetrials.mining.quality import (
    QualityAssessment,
    assess_commit_quality,
    meets_quality,
    quality_rank,
)
from codetrials.mining.seeds import (
    TaskSeed,
    seeds_from_changelog,
    seeds_from_issues,
)
from codetrials.mining.suite_generator import generate_suite, render_suite_yaml
from codetrials.mining.validation import (
    SuiteValidation,
    TaskValidation,
    validate_suite,
)

__all__ = [
    "CommitCandidate",
    "FileChange",
    "GeneratedSuite",
    "GeneratedTask",
    "GitHistoryError",
    "GitHubError",
    "InspectionReport",
    "PullRequest",
    "QualityAssessment",
    "SuiteValidation",
    "TaskSeed",
    "TaskValidation",
    "assess_commit_quality",
    "fetch_merged_pull_requests",
    "generate_suite",
    "inspect_suite_document",
    "meets_quality",
    "mine_commits",
    "parse_commit_range",
    "parse_since",
    "promote_suite_document",
    "quality_of_task",
    "quality_rank",
    "render_suite_yaml",
    "seeds_from_changelog",
    "seeds_from_issues",
    "suite_from_pull_requests",
    "validate_suite",
]
