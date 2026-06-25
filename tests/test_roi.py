from __future__ import annotations

from pathlib import Path

from codetrials.roi import (
    ROIInputs,
    calculate_roi,
    load_inputs,
    worksheet_template,
)


def test_calculate_basic() -> None:
    result = calculate_roi(ROIInputs())
    assert result.estimated_time_saved_hours > 0
    assert result.estimated_review_cost > 0
    assert result.cost_per_trusted_pr > 0
    assert "estimates" in result.note.lower()


def test_payback_period() -> None:
    inputs = ROIInputs(
        manual_prs_replaced=30, average_review_time_minutes=20, developer_hourly_cost=100,
        codetrials_cost_per_month=299,
    )
    result = calculate_roi(inputs)
    # 30 PRs * 20min = 10h saved * $100 = $1000 value; payback 299/1000 ≈ 0.3 months.
    assert result.payback_period_months is not None
    assert 0.2 < result.payback_period_months < 0.4


def test_wasted_spend_scales_with_block_rate() -> None:
    low = calculate_roi(ROIInputs(blocked_rate=0.0, agent_cost_per_month=200))
    high = calculate_roi(ROIInputs(blocked_rate=0.5, agent_cost_per_month=200))
    assert low.wasted_agent_spend == 0.0
    assert high.wasted_agent_spend == 100.0


def test_worksheet_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "roi.yaml"
    path.write_text(worksheet_template(), encoding="utf-8")
    inputs = load_inputs(path)
    assert inputs.developer_hourly_cost == ROIInputs().developer_hourly_cost


def test_load_inputs_overrides(tmp_path: Path) -> None:
    path = tmp_path / "roi.yaml"
    path.write_text("developer_hourly_cost: 150\nagent_prs_per_month: 80\n", encoding="utf-8")
    inputs = load_inputs(path)
    assert inputs.developer_hourly_cost == 150.0
    assert inputs.agent_prs_per_month == 80.0
    # Unspecified fields keep defaults.
    assert inputs.codetrials_cost_per_month == ROIInputs().codetrials_cost_per_month
