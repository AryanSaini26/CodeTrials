from dataclasses import replace

from codetrials.report.suite import build_leaderboard
from codetrials.report.trials import matched_trials
from codetrials.results import RunResult
from codetrials.runtime.runner import CommandResult
from codetrials.verify.engine import VerificationResult
from tests.test_report import sample_result


def trial(i: int, price: float | None = 1) -> RunResult:
    check = VerificationResult("behavior", True, 1, CommandResult(("test",), 0, 5, "", ""))
    return replace(
        sample_result(),
        run_id=str(i),
        attempt=i,
        estimated_cost_usd=price,
        cost_available=price is not None,
        baseline_reproduced=True,
        baseline_evaluated=True,
        baseline_valid=True,
        verifications=(check,),
    )


def test_paired_estimator_and_fixed_budget_cost() -> None:
    runs = (trial(1), replace(trial(2), status="failed"), trial(3), trial(4))
    (row,) = matched_trials(runs, k=2)
    assert row.pass_all == 0.5 and row.pass_any == 1
    assert row.se_all is None and row.verified_tasks == 1
    assert row.usd_per_verified_fix == 2 and row.pareto is True
    assert row.duration_ms == 24
    assert matched_trials(tuple(reversed(runs)), k=2) == (row,)


def test_missing_trials_and_bad_prices_never_improve_cost() -> None:
    runs = (trial(1), trial(2, None))
    (item,) = build_leaderboard(runs)
    assert item.cost_coverage == 0.5 and item.cost_per_passed_run_usd is None
    (row,) = matched_trials(runs, k=2)
    assert row.usd_per_verified_fix is None and row.pareto is None
    other = replace(trial(1), agent_name="other")
    first, second = matched_trials((*runs, other), k=2)
    assert first.pass_all is second.pass_all is None and second.missing == 1
    assert matched_trials((trial(1), trial(1)), k=2)[0].matched == 0


def test_frontier_requires_verified_outcomes_and_equal_task_weights() -> None:
    first = trial(1)
    second = replace(trial(1), task_id="b", status="failed")
    rows = matched_trials(
        (
            first,
            second,
            replace(trial(2), task_id="b", status="failed"),
            replace(first, agent_name="b", estimated_cost_usd=5),
            replace(second, agent_name="b"),
        ),
        k=1,
    )
    assert rows[0].pass_all == rows[0].pass_any == 0.5
    assert rows[0].se_all == 0.5 and rows[0].pareto and rows[1].pareto is False
    for unverified in (replace(first, baseline_valid=False), replace(first, verifications=())):
        assert matched_trials((unverified,), k=1)[0].usd_per_verified_fix is None


def test_excludes_incomplete_or_incomparable_traces() -> None:
    one, two = trial(1), trial(2)
    for invalid in (
        replace(two, base_commit="moved"),
        replace(two, sandbox="docker"),
        replace(two, status="error"),
    ):
        (result,) = matched_trials((one, invalid), k=2)
        assert result.matched == 0 and result.pareto is None
