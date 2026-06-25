from __future__ import annotations

from pathlib import Path

import pytest

from codetrials.billing import (
    PLANS,
    current_plan_name,
    get_plan,
    has_feature,
    plan_names,
    set_plan,
    within_limit,
)


def test_plans_defined() -> None:
    assert set(plan_names()) == {
        "free",
        "private-report",
        "team-beta",
        "self-hosted-beta",
        "enterprise",
    }


def test_get_unknown_plan_raises() -> None:
    with pytest.raises(ValueError):
        get_plan("ultra")


def test_feature_entitlements() -> None:
    assert has_feature(PLANS["team-beta"], "github_app")
    assert not has_feature(PLANS["free"], "github_app")


def test_within_limit() -> None:
    free = PLANS["free"]
    assert within_limit(free, "reports_per_month", 5)
    assert not within_limit(free, "reports_per_month", 6)
    # Unlimited plans never exceed.
    assert within_limit(PLANS["enterprise"], "reports_per_month", 10_000)


def test_default_plan_is_free(tmp_path: Path) -> None:
    assert current_plan_name(tmp_path) == "free"


def test_set_and_read_plan(tmp_path: Path) -> None:
    set_plan(tmp_path, "team-beta")
    assert current_plan_name(tmp_path) == "team-beta"
