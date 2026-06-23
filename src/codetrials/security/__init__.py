"""Advanced security analysis: insecure-code patterns, optional tools, injection."""

from codetrials.security.analyzer import (
    SecurityFinding,
    SecurityReport,
    analyze_diff,
    analyze_run_directory,
    write_report,
)
from codetrials.security.prompt_injection import InjectionHit, scan_path, scan_text
from codetrials.security.tools import (
    ToolResult,
    installed_tools,
    run_tool,
    supported_tools,
    tool_available,
)

__all__ = [
    "InjectionHit",
    "SecurityFinding",
    "SecurityReport",
    "ToolResult",
    "analyze_diff",
    "analyze_run_directory",
    "installed_tools",
    "run_tool",
    "scan_path",
    "scan_text",
    "supported_tools",
    "tool_available",
    "write_report",
]
