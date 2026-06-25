from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
import yaml

from codetrials.policy import (
    PolicyConfig,
    render_template,
    template_names,
)
from codetrials.policy.templates import get_template


def _load_policy(text: str) -> PolicyConfig:
    document: object = yaml.safe_load(text)
    body: object = document
    if isinstance(document, dict):
        mapping = cast("dict[str, object]", document)
        body = mapping.get("policy", mapping)
    return PolicyConfig.model_validate(body)


def test_all_templates_listed() -> None:
    assert set(template_names()) == {
        "permissive",
        "startup-standard",
        "security-sensitive",
        "fintech",
        "healthcare",
        "open-source-maintainer",
        "ai-agent-strict",
        "enterprise-conservative",
        "docs-only-agents",
        "security-sensitive-repos",
    }


@pytest.mark.parametrize("name", sorted(template_names()))
def test_every_template_validates(name: str) -> None:
    policy = _load_policy(render_template(name))
    assert policy.mode in ("warn", "block")
    assert "secret_detected" in policy.block_on


def test_fintech_is_block_mode() -> None:
    policy = _load_policy(render_template("fintech"))
    assert policy.mode == "block"
    assert "public_pass_hidden_fail" in policy.block_on
    assert "payment_code_change" in policy.require_approval_on


def test_unknown_template_raises() -> None:
    with pytest.raises(ValueError):
        render_template("nope")


def test_repo_templates_match_module() -> None:
    root = Path(__file__).resolve().parents[1] / "policies"
    for name in template_names():
        assert (root / f"{name}.yaml").read_text(encoding="utf-8") == render_template(name)


def test_template_descriptions_present() -> None:
    for name in template_names():
        assert get_template(name).description


def test_permissive_has_no_required_approvals() -> None:
    policy = _load_policy(render_template("permissive"))
    assert cast("list[str]", policy.require_approval_on) == []
