# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 6: skillsets."""

from __future__ import annotations

import pytest

from codetrials.skillchain.skillset import SkillsetError, build_skillset, validate_skillset
from tests.skillchain_fixtures import playbook_package, skill_package


def test_build_skillset() -> None:
    skillset = build_skillset([playbook_package("a"), skill_package("b")])
    assert skillset.skillset_id.startswith("ctskillset_")
    assert validate_skillset(skillset) == []
    assert len(skillset.packages) == 2


def test_duplicate_names_rejected() -> None:
    with pytest.raises(SkillsetError):
        build_skillset([playbook_package("dup"), skill_package("dup")])
