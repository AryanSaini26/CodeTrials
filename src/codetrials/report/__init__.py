"""Machine-readable and human-readable run reports."""

from codetrials.report.render import render_html_report, render_json_report, write_reports
from codetrials.report.suite import build_leaderboard, write_suite_reports

__all__ = [
    "build_leaderboard",
    "render_html_report",
    "render_json_report",
    "write_reports",
    "write_suite_reports",
]
