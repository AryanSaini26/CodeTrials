"""Configurable retention alerts on agent trust, security, and block rates."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

from codetrials.analytics import OrgMetrics


@dataclass(frozen=True, slots=True)
class AlertConfig:
    security_finding_rate_max: float = 0.2
    policy_block_rate_max: float = 0.3
    min_trust_rate: float = 0.5


@dataclass(frozen=True, slots=True)
class Alert:
    code: str
    message: str


def _config_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "alerts.json"


def load_alert_config(repo_root: Path) -> AlertConfig:
    path = _config_path(repo_root)
    if not path.is_file():
        return AlertConfig()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return AlertConfig()
    if not isinstance(raw, dict):
        return AlertConfig()
    data = cast("dict[str, object]", raw)
    defaults = asdict(AlertConfig())
    merged = {key: _num(data.get(key, value), value) for key, value in defaults.items()}
    return AlertConfig(**merged)  # type: ignore[arg-type]


def save_alert_config(repo_root: Path, config: AlertConfig) -> None:
    path = _config_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(config), indent=2), encoding="utf-8")


def evaluate_alerts(metrics: OrgMetrics, config: AlertConfig) -> tuple[Alert, ...]:
    """Return the alerts triggered by current org metrics."""
    alerts: list[Alert] = []
    if metrics.evaluations == 0:
        return ()
    if metrics.security_finding_rate > config.security_finding_rate_max:
        alerts.append(
            Alert(
                "high-security-finding-rate",
                f"Security finding rate {metrics.security_finding_rate:.0%} exceeds "
                f"{config.security_finding_rate_max:.0%}.",
            )
        )
    if metrics.policy_block_rate > config.policy_block_rate_max:
        alerts.append(
            Alert(
                "high-block-rate",
                f"Policy block rate {metrics.policy_block_rate:.0%} exceeds "
                f"{config.policy_block_rate_max:.0%}.",
            )
        )
    trust_rate = metrics.trusted / metrics.evaluations
    if trust_rate < config.min_trust_rate:
        alerts.append(
            Alert(
                "low-trust-rate",
                f"Trusted rate {trust_rate:.0%} is below {config.min_trust_rate:.0%}.",
            )
        )
    return tuple(alerts)


def _num(value: object, default: float) -> float:
    if isinstance(value, bool):
        return default
    if isinstance(value, int | float):
        return float(value)
    return default
