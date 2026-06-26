from __future__ import annotations

from codetrials.edition import EDITIONS, edition_features, feature_matrix


def test_runtime_edition_exists() -> None:
    assert "runtime" in EDITIONS
    runtime = edition_features("runtime")
    assert runtime.features["runtime_pre_action_enforcement"] is True
    assert runtime.features["runtime_tool_gateway"] is True
    assert runtime.features["runtime_dashboard"] is True


def test_team_lacks_runtime_features() -> None:
    team = edition_features("team")
    assert team.features["runtime_pre_action_enforcement"] is False


def test_enterprise_has_all_runtime_features() -> None:
    enterprise = edition_features("enterprise")
    assert all(
        enterprise.features[key]
        for key in enterprise.features
        if key.startswith("runtime_")
    )


def test_matrix_includes_runtime_column() -> None:
    matrix = feature_matrix()
    assert "runtime" in matrix
    assert "open-source" in matrix
    assert "team" in matrix
    assert "enterprise" in matrix
