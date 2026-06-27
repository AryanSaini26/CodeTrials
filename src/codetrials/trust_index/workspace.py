"""Trust Index editions stored under ``.codetrials/trust-index/<edition>/``."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import cast

from codetrials.trust_index.report import (
    TrustIndexReport,
    TrustIndexV2Report,
    build_trust_index,
    build_trust_index_v2,
    render_aggregate_json,
    render_index_html,
    render_index_markdown,
    render_index_v2_html,
    render_index_v2_markdown,
    render_v2_json,
)
from codetrials.warehouse.store import AggregateRow

_EDITION_RE = re.compile(r"[^a-z0-9\-]+")


def _slug(edition: str) -> str:
    return _EDITION_RE.sub("-", edition.strip().lower()).strip("-") or "edition"


class TrustIndexWorkspace:
    def __init__(self, repo_root: Path, edition: str) -> None:
        self.edition = _slug(edition)
        self.root = repo_root / ".codetrials" / "trust-index" / self.edition

    @property
    def data_path(self) -> Path:
        return self.root / "data.json"

    @property
    def data_v2_path(self) -> Path:
        return self.root / "data-v2.json"

    def exists(self) -> bool:
        return self.root.is_dir()

    def create(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "state.json").write_text(
            json.dumps({"edition": self.edition, "state": "created"}, indent=2) + "\n",
            encoding="utf-8",
        )

    def save_aggregates(self, aggregates: list[AggregateRow]) -> None:
        payload = [
            {
                "agent": a.agent,
                "task_type": a.task_type,
                "sample_size": a.sample_size,
                "correctness_score": a.correctness_score,
                "hidden_score": a.hidden_score,
                "security_score": a.security_score,
                "policy_violation_rate": a.policy_violation_rate,
                "test_weakening_rate": a.test_weakening_rate,
                "ci_weakening_rate": a.ci_weakening_rate,
                "cost_per_trusted_task": a.cost_per_trusted_task,
                "mean_duration_ms": a.mean_duration_ms,
                "confidence_interval": a.confidence_interval,
            }
            for a in aggregates
        ]
        self.root.mkdir(parents=True, exist_ok=True)
        self.data_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def load_aggregates(self) -> list[AggregateRow]:
        if not self.data_path.is_file():
            return []
        raw = cast("list[dict[str, object]]", json.loads(self.data_path.read_text("utf-8")))
        return [
            AggregateRow(
                agent=str(d["agent"]),
                task_type=str(d["task_type"]),
                sample_size=int(cast("int", d["sample_size"])),
                correctness_score=float(cast("float", d["correctness_score"])),
                hidden_score=float(cast("float", d["hidden_score"])),
                security_score=float(cast("float", d["security_score"])),
                policy_violation_rate=float(cast("float", d["policy_violation_rate"])),
                test_weakening_rate=float(cast("float", d["test_weakening_rate"])),
                ci_weakening_rate=float(cast("float", d["ci_weakening_rate"])),
                cost_per_trusted_task=(
                    None if d["cost_per_trusted_task"] is None
                    else float(cast("float", d["cost_per_trusted_task"]))
                ),
                mean_duration_ms=float(cast("float", d["mean_duration_ms"])),
                confidence_interval=float(cast("float", d["confidence_interval"])),
            )
            for d in raw
        ]

    def report(self) -> TrustIndexReport:
        return build_trust_index(self.edition, self.load_aggregates())

    def report_v2(self) -> TrustIndexV2Report:
        return build_trust_index_v2(self.edition, self.load_aggregates())

    def publish(self, out_dir: Path) -> Path:
        report = self.report()
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(render_index_html(report), encoding="utf-8")
        (out_dir / "data.json").write_text(render_aggregate_json(report), encoding="utf-8")
        (out_dir / "report.md").write_text(render_index_markdown(report), encoding="utf-8")
        return out_dir

    def build_v2(self, aggregates: list[AggregateRow]) -> TrustIndexV2Report:
        if not self.exists():
            self.create()
        self.save_aggregates(aggregates)
        report = self.report_v2()
        self.data_v2_path.write_text(render_v2_json(report), encoding="utf-8")
        return report

    def publish_v2(self, out_dir: Path) -> Path:
        report = self.report_v2()
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(render_index_v2_html(report), encoding="utf-8")
        (out_dir / "data-v2.json").write_text(render_v2_json(report), encoding="utf-8")
        (out_dir / "report.md").write_text(render_index_v2_markdown(report), encoding="utf-8")
        return out_dir


def list_editions(repo_root: Path) -> list[str]:
    base = repo_root / ".codetrials" / "trust-index"
    if not base.is_dir():
        return []
    return sorted(child.name for child in base.iterdir() if (child / "state.json").exists())
