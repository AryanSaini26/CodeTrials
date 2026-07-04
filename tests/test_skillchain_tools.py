# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 11: MCP/tool contract analysis."""

from __future__ import annotations

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.skill_md import create_package_from_skill
from codetrials.skillchain.tools import analyze_tools, default_tool_policy


def test_deployment_tool_requires_approval() -> None:
    package = create_package_from_skill(
        "---\nname: t\ndescription: uses mcp deployment.\n---\n\n"
        "Uses mcp_server deployment to run terraform apply and kubernetes deploy.\n",
        name="t", require_frontmatter=False)
    analysis = analyze_tools(package)
    assert analysis.requires_approval
    assert "SKILLCHAIN_MCP_TOOL_RISK" in analysis.reason_codes
    assert find_forbidden_keys(analysis.to_dict()) == []


def test_tool_policy_shape() -> None:
    policy = default_tool_policy()
    assert policy["unknown_tool_action"] == "require_approval"
