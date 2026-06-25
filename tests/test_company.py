from __future__ import annotations

import zipfile
from pathlib import Path

from codetrials.company import (
    build_data_room,
    collect_founder_metrics,
    render_weekly_report,
)
from codetrials.site import SITE_PAGES, generate_site


def test_founder_metrics_have_known_and_unknown(tmp_path: Path) -> None:
    metrics = collect_founder_metrics(tmp_path)
    labels = {m.label for m in metrics.metrics}
    assert "reports_generated" in labels
    assert "leads" in labels
    revenue = metrics.get("revenue_usd")
    assert revenue is not None
    assert revenue.value is None  # never fabricated
    assert revenue.next_action


def test_weekly_report_labels_unknowns(tmp_path: Path) -> None:
    report = render_weekly_report(collect_founder_metrics(tmp_path))
    assert "weekly founder report" in report
    assert "unknown (not tracked locally)" in report
    assert "never" in report  # honesty note


def test_data_room_contains_docs_and_traction(tmp_path: Path) -> None:
    out = build_data_room(tmp_path, tmp_path / "data-room.zip")
    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())
        assert "product-overview.md" in names
        assert "acquisition-thesis.md" in names
        assert "traction-metrics.md" in names
        assert "benchmark-results.md" in names
        traction = archive.read("traction-metrics.md").decode("utf-8")
    assert "Traction metrics" in traction


def test_site_generates_all_pages(tmp_path: Path) -> None:
    result = generate_site(tmp_path, tmp_path / "site")
    for page in SITE_PAGES:
        assert (result.out_dir / f"{page}.html").exists()
    index = (result.out_dir / "index.html").read_text(encoding="utf-8")
    assert "Can this AI coding agent safely modify" in index


def test_site_copies_screenshots(tmp_path: Path) -> None:
    shots = tmp_path / "marketplace" / "screenshots"
    shots.mkdir(parents=True)
    (shots / "demo.png").write_bytes(b"\x89PNG\r\n")
    result = generate_site(tmp_path, tmp_path / "site", screenshots=True)
    assert result.screenshots == 1
    assert (result.out_dir / "screenshots" / "demo.png").exists()
