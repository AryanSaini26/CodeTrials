from __future__ import annotations

import pytest

from codetrials.edition import (
    EDITIONS,
    current_edition,
    edition_features,
    feature_matrix,
)


def test_current_edition_is_open_source() -> None:
    assert current_edition().name == "open-source"
    assert current_edition().features["local_engine"] is True


def test_open_source_has_no_cloud_upload() -> None:
    assert edition_features("open-source").features["cloud_upload"] is False


def test_team_edition_enables_cloud_upload() -> None:
    assert edition_features("team").features["cloud_upload"] is True


def test_enterprise_enables_everything() -> None:
    assert all(edition_features("enterprise").features.values())


def test_unknown_edition_raises() -> None:
    with pytest.raises(ValueError):
        edition_features("ultra")


def test_feature_matrix_covers_all_editions() -> None:
    matrix = feature_matrix()
    assert set(matrix) == set(EDITIONS)
