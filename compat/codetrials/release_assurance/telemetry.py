"""Privacy-safe post-release telemetry model.

Models synthetic or imported post-release telemetry as a set of categorized signals, each
reduced to baseline/current buckets and a trend. No raw logs, traces, events, customer data, or
production identifiers are represented — only signal categories and buckets.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast

SIGNAL_CATEGORIES: tuple[str, ...] = (
    "error_rate", "latency", "availability", "auth_failure_rate", "payment_failure_rate",
    "security_validation_regression", "secret_leak_signal", "egress_anomaly",
    "dependency_error", "database_error",
)
BUCKETS: tuple[str, ...] = ("low", "medium", "high", "critical", "unknown")
TRENDS: tuple[str, ...] = ("improving", "stable", "worsening", "unknown")
WINDOWS: tuple[str, ...] = ("5m", "15m", "1h", "24h")
SOURCES: tuple[str, ...] = (
    "fixture", "datadog", "prometheus", "sentry", "github_actions", "custom",
)

_BUCKET_RANK: dict[str, int] = {"low": 0, "medium": 1, "high": 2, "critical": 3, "unknown": 0}


class TelemetryError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Signal:
    category: str
    baseline_bucket: str
    current_bucket: str
    trend: str

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "baseline_bucket": self.baseline_bucket,
            "current_bucket": self.current_bucket,
            "trend": self.trend,
        }

    def regressed(self) -> bool:
        return _BUCKET_RANK.get(self.current_bucket, 0) > _BUCKET_RANK.get(
            self.baseline_bucket, 0)


@dataclass(frozen=True, slots=True)
class TelemetrySummary:
    telemetry_id: str
    schema_version: str
    release_candidate_id: str
    source: str
    window: str
    signals: tuple[Signal, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "telemetry_id": self.telemetry_id,
            "schema_version": self.schema_version,
            "release_candidate_id": self.release_candidate_id,
            "source": self.source,
            "window": self.window,
            "signals": [s.to_dict() for s in self.signals],
            "regressed_categories": list(self.regressed_categories()),
            "worst_bucket": self.worst_bucket(),
        }

    def regressed_categories(self) -> tuple[str, ...]:
        return tuple(s.category for s in self.signals if s.regressed())

    def worst_bucket(self) -> str:
        if not self.signals:
            return "unknown"
        return max((s.current_bucket for s in self.signals),
                   key=lambda b: _BUCKET_RANK.get(b, 0))


def parse_telemetry(payload: dict[str, object]) -> TelemetrySummary:
    signals_raw = payload.get("signals")
    if not isinstance(signals_raw, list):
        raise TelemetryError("telemetry payload has no 'signals' list")
    signals: list[Signal] = []
    for raw in cast("list[object]", signals_raw):
        record = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
        signals.append(Signal(
            category=str(record.get("category", "unknown")),
            baseline_bucket=str(record.get("baseline_bucket", "unknown")),
            current_bucket=str(record.get("current_bucket", "unknown")),
            trend=str(record.get("trend", "unknown")),
        ))
    return TelemetrySummary(
        telemetry_id=str(payload.get("telemetry_id", "cttel_unknown")),
        schema_version=str(payload.get("schema_version", "1.0")),
        release_candidate_id=str(payload.get("release_candidate_id", "latest")),
        source=str(payload.get("source", "fixture")),
        window=str(payload.get("window", "15m")),
        signals=tuple(signals),
    )


def load_telemetry(path: Path) -> TelemetrySummary:
    if not path.is_file():
        raise TelemetryError(f"no such telemetry fixture: {path}")
    payload = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    return parse_telemetry(payload)


def validate_telemetry(summary: TelemetrySummary) -> list[str]:
    problems: list[str] = []
    if summary.source not in SOURCES:
        problems.append(f"invalid source: {summary.source}")
    if summary.window not in WINDOWS:
        problems.append(f"invalid window: {summary.window}")
    for signal in summary.signals:
        if signal.category not in SIGNAL_CATEGORIES:
            problems.append(f"invalid signal category: {signal.category}")
        if signal.current_bucket not in BUCKETS:
            problems.append(f"invalid bucket: {signal.current_bucket}")
        if signal.trend not in TRENDS:
            problems.append(f"invalid trend: {signal.trend}")
    return problems


def summarize_telemetry(summary: TelemetrySummary) -> str:
    lines = [
        "# Telemetry summary",
        "",
        f"Source: {summary.source}, window: {summary.window}",
        f"Worst current bucket: {summary.worst_bucket()}",
        "",
        "## Signals",
    ]
    for signal in summary.signals:
        flag = " (regressed)" if signal.regressed() else ""
        lines.append(
            f"- {signal.category}: {signal.baseline_bucket} -> {signal.current_bucket} "
            f"({signal.trend}){flag}")
    lines.append("")
    return "\n".join(lines)
