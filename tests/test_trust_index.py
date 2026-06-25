from __future__ import annotations

import json
from pathlib import Path

from codetrials.trust_index import (
    TrustIndexWorkspace,
    build_trust_index,
    render_index_html,
    render_index_markdown,
    trust_index_payload,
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
