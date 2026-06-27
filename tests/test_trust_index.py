from __future__ import annotations

import json
from pathlib import Path

from codetrials.trust_index import (
    TrustIndexWorkspace,
    build_trust_index,
    build_trust_index_v2,
    render_index_html,
    render_index_markdown,
    render_index_v2_html,
    render_index_v2_markdown,
    render_v2_json,
    trust_index_payload,
    trust_index_v2_payload,
)
from codetrials.warehouse.store import AggregateRow


def _aggregates() -> list[AggregateRow]:
    return [
        AggregateRow("claude", "docs", 10, 0.95, 1.0, 1.0, 0.0, 0.0, 0.0, 0.01, 1200.0, 0.05),
        AggregateRow("risky", "auth", 8, 0.70, 0.75, 0.5, 0.5, 0.25, 0.1, 0.02, 2000.0, 0.2),
    ]


def test_build_has_antioverclaiming() -> None:
    report = build_trust_index("2026-q3", _aggregates())
    assert report.not_universal_warning
    assert any("NOT a universal" in limit for limit in report.limitations)
    assert report.total_samples == 18
    assert set(report.agents) == {"claude", "risky"}


def test_markdown_includes_required_sections() -> None:
    md = render_index_markdown(build_trust_index("2026-q3", _aggregates()))
    for section in ("Methodology", "Leaderboard", "Top failures", "Recommendations",
                    "Limitations"):
        assert section in md
    assert "NOT a universal ranking" in md


def test_html_renders() -> None:
    html = render_index_html(build_trust_index("2026-q3", _aggregates()))
    assert "Trust Index" in html
    assert "risky" in html


def test_payload_is_json_serializable() -> None:
    payload = trust_index_payload(build_trust_index("2026-q3", _aggregates()))
    text = json.dumps(payload)
    assert "aggregates" in text
    assert "sample_size" in text


def test_workspace_lifecycle(tmp_path: Path) -> None:
    workspace = TrustIndexWorkspace(tmp_path, "2026-Q3")
    workspace.create()
    assert workspace.edition == "2026-q3"
    workspace.save_aggregates(_aggregates())
    loaded = workspace.load_aggregates()
    assert len(loaded) == 2
    site = workspace.publish(tmp_path / "site")
    assert (site / "index.html").exists()
    assert (site / "data.json").exists()
    assert (site / "report.md").exists()
    data = json.loads((site / "data.json").read_text(encoding="utf-8"))
    assert data["total_samples"] == 18


def test_v2_report_has_required_dimensions_and_ranking() -> None:
    report = build_trust_index_v2("public", _aggregates())
    assert report.rows[0].agent == "claude"
    assert report.rows[0].rank == 1
    assert report.rows[0].agent_version == "unknown"
    assert report.rows[0].language == "unknown"
    assert report.rows[0].repo_category == "unknown"
    assert report.rows[0].pr_acceptance_proxy == 1.0
    assert report.rows[1].runtime_block_rate == 0.5
    assert report.rows[1].confidence == "low"
    assert "Opt-in aggregate data" in report.opt_in_data_notice


def test_v2_payload_and_renderers_include_limitations() -> None:
    report = build_trust_index_v2("public", _aggregates())
    payload = trust_index_v2_payload(report)
    assert payload["schema_version"] == "trust-index-v2"
    assert "rows" in payload
    md = render_index_v2_markdown(report)
    html = render_index_v2_html(report)
    json_text = render_v2_json(report)
    assert "Dependency risk" in md
    assert "NOT a universal ranking" in md
    assert "Trust Index v2" in html
    assert "security_finding_rate" in json_text


def test_workspace_v2_lifecycle(tmp_path: Path) -> None:
    workspace = TrustIndexWorkspace(tmp_path, "Public 2026")
    report = workspace.build_v2(_aggregates())
    assert report.total_samples == 18
    assert workspace.data_v2_path.exists()
    site = workspace.publish_v2(tmp_path / "site-v2")
    assert (site / "index.html").exists()
    assert (site / "data-v2.json").exists()
    assert (site / "report.md").exists()
    data = json.loads((site / "data-v2.json").read_text(encoding="utf-8"))
    assert data["schema_version"] == "trust-index-v2"
