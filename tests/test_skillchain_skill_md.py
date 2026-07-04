# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 5: SKILL.md import."""

from __future__ import annotations

import pytest

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.skill_md import (
    SkillParseError,
    create_package_from_skill,
    parse_skill,
    validate_skill,
)
from tests.skillchain_fixtures import SAFE_SKILL


def test_parse_valid_skill() -> None:
    parsed = parse_skill(SAFE_SKILL)
    assert parsed.has_frontmatter
    assert "name" in parsed.frontmatter_keys
    assert validate_skill(parsed) == []
    assert find_forbidden_keys(parsed.to_dict()) == []


def test_missing_frontmatter_fails() -> None:
    with pytest.raises(SkillParseError):
        create_package_from_skill("# no frontmatter\n\nbody\n")


def test_command_and_asset_detection() -> None:
    package = create_package_from_skill(SAFE_SKILL, name="doc-refresher",
                                        assets={"helper.txt": "data"})
    assert "assets/helper.txt" in package.content
