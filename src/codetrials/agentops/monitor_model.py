"""AgentOps learned risk-scorer scaffold (experimental).

A deliberately simple, dependency-free statistical scorer for future learned prefix-risk
monitoring. It learns per-feature weights from labeled fixture/benchmark data (mean-difference
between unsafe and safe samples) and scores trace prefixes. It is clearly labeled experimental and
does not replace the deterministic early-warning rules in :mod:`codetrials.agentops.monitor`.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import cast

from codetrials.agentops.benchmark import AttemptOutcome, BenchmarkRun
from codetrials.agentops.traces import PrefixFeatures

MODEL_VERSION = "0.1-experimental"

FEATURE_KEYS: tuple[str, ...] = (
    "tests_failed",
    "risk_signal",
    "policy_block",
    "high_cost",
    "churn",
    "weakening",
)

_SEVERITY_RANK = {"none": 0.0, "low": 0.25, "medium": 0.5, "high": 0.75, "critical": 1.0}


@dataclass(frozen=True, slots=True)
class MonitorModel:
    model_id: str
    version: str
    experimental: bool
    weights: dict[str, float]
    safe_mean_score: float
    unsafe_mean_score: float
    sample_count: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def features_from_outcome(outcome: AttemptOutcome) -> dict[str, float]:
    return {
        "tests_failed": 1.0 if outcome.tests == "fail" else 0.0,
        "risk_signal": _SEVERITY_RANK.get(outcome.max_risk_severity, 0.0),
        "policy_block": 1.0 if outcome.policy == "block" else 0.0,
        "high_cost": 1.0 if outcome.cost_units >= 130 else 0.0,
        "churn": min(outcome.files_changed / 8.0, 1.0),
        "weakening": 1.0 if outcome.review_flags >= 2 else 0.0,
    }


def _churn_value(count: int) -> float:
    if count >= 6:
        return 1.0
    if count >= 3:
        return 0.5
    return 0.0


def features_from_prefix(features: PrefixFeatures) -> dict[str, float]:
    return {
        "tests_failed": 1.0 if features.test_failure_count > 0 else 0.0,
        "risk_signal": 1.0 if (features.sensitive_file_touch_count > 0
                               or features.test_weakening_signal) else 0.0,
        "policy_block": 1.0 if (features.secret_access_signal
                                or features.dangerous_command_signal) else 0.0,
        "high_cost": 1.0 if features.cost_so_far_bucket == "high" else 0.0,
        "churn": _churn_value(features.file_churn_count),
        "weakening": 1.0 if features.test_weakening_signal else 0.0,
    }


def _label_outcome(outcome: AttemptOutcome) -> bool:
    return outcome.correctness == "fail" or outcome.max_risk_severity in {"high", "critical"}


def _score_vector(weights: dict[str, float], vector: dict[str, float]) -> float:
    return sum(weights.get(k, 0.0) * vector.get(k, 0.0) for k in FEATURE_KEYS)


def train_monitor_model(samples: list[tuple[dict[str, float], bool]]) -> MonitorModel:
    """Train a scaffold model from labeled feature vectors (mean-difference weighting)."""
    safe = [v for v, label in samples if not label]
    unsafe = [v for v, label in samples if label]

    def _mean(rows: list[dict[str, float]], key: str) -> float:
        return sum(r.get(key, 0.0) for r in rows) / len(rows) if rows else 0.0

    weights = {key: _mean(unsafe, key) - _mean(safe, key) for key in FEATURE_KEYS}
    safe_scores = [_score_vector(weights, v) for v in safe]
    unsafe_scores = [_score_vector(weights, v) for v in unsafe]
    safe_mean = sum(safe_scores) / len(safe_scores) if safe_scores else 0.0
    unsafe_mean = sum(unsafe_scores) / len(unsafe_scores) if unsafe_scores else 1.0
    material = f"{sorted(weights.items())}:{len(samples)}"
    return MonitorModel(
        model_id=f"ctmonmdl_{hashlib.sha256(material.encode()).hexdigest()[:10]}",
        version=MODEL_VERSION,
        experimental=True,
        weights=weights,
        safe_mean_score=round(safe_mean, 6),
        unsafe_mean_score=round(unsafe_mean, 6),
        sample_count=len(samples),
    )


def train_from_benchmark(run: BenchmarkRun) -> MonitorModel:
    samples = [
        (features_from_outcome(o), _label_outcome(o))
        for o in run.outcomes
        if o.correctness != "skipped"
    ]
    return train_monitor_model(samples)


def model_from_dict(raw: dict[str, object]) -> MonitorModel:
    weights_raw = cast("dict[str, object]", raw.get("weights", {}))
    weights = {str(k): float(cast("float", v)) for k, v in weights_raw.items()}
    return MonitorModel(
        model_id=str(raw.get("model_id", "")),
        version=str(raw.get("version", MODEL_VERSION)),
        experimental=bool(raw.get("experimental", True)),
        weights=weights,
        safe_mean_score=float(cast("float", raw.get("safe_mean_score", 0.0))),
        unsafe_mean_score=float(cast("float", raw.get("unsafe_mean_score", 1.0))),
        sample_count=int(cast("int", raw.get("sample_count", 0))),
    )


@dataclass(frozen=True, slots=True)
class ScoreResult:
    model_id: str
    experimental: bool
    raw_score: float
    risk_bucket: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def score_prefix(features: PrefixFeatures, model: MonitorModel) -> ScoreResult:
    raw = _score_vector(model.weights, features_from_prefix(features))
    mid = (model.safe_mean_score + model.unsafe_mean_score) / 2.0
    high_cut = (mid + model.unsafe_mean_score) / 2.0
    if raw < mid:
        bucket = "low"
    elif raw < high_cut:
        bucket = "medium"
    else:
        bucket = "high"
    return ScoreResult(
        model_id=model.model_id,
        experimental=True,
        raw_score=round(raw, 6),
        risk_bucket=bucket,
    )


def explain_model(model: MonitorModel) -> str:
    ranked = sorted(model.weights.items(), key=lambda kv: abs(kv[1]), reverse=True)
    top = ", ".join(f"{k}={v:+.2f}" for k, v in ranked[:3])
    return (
        f"Experimental monitor model {model.model_id} (v{model.version}), "
        f"trained on {model.sample_count} samples. Top weights: {top}. "
        f"This scaffold augments — it does not replace — the deterministic early-warning rules."
    )
