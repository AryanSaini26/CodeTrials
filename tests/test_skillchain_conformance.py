# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 7: conformance checker."""

from __future__ import annotations

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.conformance import check_conformance, conformance_report_html
from codetrials.skillchain.skill_md import create_package_from_skill
from tests.skillchain_fixtures import playbook_package


def test_conformant_playbook() -> None:
    result = check_conformance(playbook_package())
    assert result.status == "package_conformant"
    assert "SKILLCHAIN_PACKAGE_CONFORMANT" in result.reason_codes
    assert find_forbidden_keys(result.to_dict()) == []
    assert "<table" in conformance_report_html(result)


def test_nonconformant_skill() -> None:
    package = create_package_from_skill("# no frontmatter\n\nbody\n",
                                        name="nc", require_frontmatter=False)
    result = check_conformance(package)
    assert result.status == "package_nonconformant"
    assert "SKILLCHAIN_PACKAGE_NONCONFORMANT" in result.reason_codes
