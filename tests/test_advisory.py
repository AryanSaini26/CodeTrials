import pytest
from pydantic import ValidationError

from codetrials.advisory import Observation, summarize


def test_coverage() -> None:
    rows = [
        Observation(case="1", verdict="unknown", regression=None),
        Observation(case="2", verdict="flag", regression=None, extra_ms=12),
        Observation(case="3", verdict="pass", regression=True, decision_changed=False),
        Observation(case="4", verdict="flag", regression=False, decision_changed=True),
        Observation(case="5", verdict="flag", regression=True, extra_ms=0),
        Observation(case="6", verdict="pass", regression=False),
        Observation(case="7", verdict="unknown", regression=False),
    ]
    assert summarize(rows) == dict(
        total=7,
        unreviewed=2,
        inconclusive=2,
        scored=4,
        misses=1,
        false_flags=1,
        true_flags=1,
        true_passes=1,
        timed=2,
        extra_ms=12,
        decisions_recorded=2,
        decisions_changed=1,
    )
    with pytest.raises(ValueError, match="duplicate"):
        summarize(rows + rows)


def test_invalid_metrics() -> None:
    with pytest.raises(ValidationError):
        Observation(case="x", verdict="flag", regression=True, extra_ms=-1)
    with pytest.raises(ValidationError):
        Observation.model_validate_json('{"case":"x","verdict":"pass","regression":"false"}')
