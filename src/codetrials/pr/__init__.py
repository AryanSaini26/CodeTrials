"""PR-native gate: route changed files to checks and render a gate decision."""

from codetrials.pr.changed_files import (
    changed_files_from_diff,
    changed_files_from_git,
    diff_text_from_git,
)
from codetrials.pr.comment import render_pr_comment
from codetrials.pr.gate import PRGateReport, analyze_pr
from codetrials.pr.router import FileRoute, RouteResult, route_changes

__all__ = [
    "FileRoute",
    "PRGateReport",
    "RouteResult",
    "analyze_pr",
    "changed_files_from_diff",
    "changed_files_from_git",
    "diff_text_from_git",
    "render_pr_comment",
    "route_changes",
]
