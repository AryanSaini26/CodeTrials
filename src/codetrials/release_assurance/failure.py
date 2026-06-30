"""Change failure-mode classifier.

Classifies a post-release failure associated with an AI-generated change from the telemetry
summary, outcome, and collected evidence. Conservative by design: when the signals are
ambiguous the category is ``unknown``. Public-safe: categories, buckets, and evidence hashes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

FAILURE_CATEGORIES: tuple[str, ...] = (
    "test_gap", "validation_gap", "missing_monitor", "bad_rollback_plan",
    "dependency_runtime_failure", "auth_regression", "payment_regression",
    "latency_regression", "error_rate_regression", "data_migration_regression",
    "feature_flag_misconfiguration", "agent_outside_scope_change", "unknown",
)

# Signal category -> failure category for a regressed signal.
_SIGNAL_FAILURE: dict[str, str] = {
    "payment_failure_rate": "payment_regression",
    "auth_failure_rate": "auth_regression",
    "latency": "latency_regression",
    "error_rate": "error_rate_regression",
    "security_validation_regression": "validation_gap",
    "dependency_error": "dependency_runtime_failure",
    "database_error": "data_migration_regression",
}


@dataclass(frozen=True, slots=True)
class FailureClassification:
    primary_category: str
    categories: tuple[str, ...]
    confidence: str
    evidence_hashes: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {
            "primary_category": self.primary_category,
            "categories": list(self.categories),
            "confidence": self.confidence,
            "evidence_hashes": dict(self.evidence_hashes),
        }


def _regressed(telemetry: dict[str, object]) -> list[str]:
    return [str(c) for c in cast("list[object]", telemetry.get("regressed_categories", []))]


def classify_failure(
    outcome: dict[str, object],
    telemetry: dict[str, object],
    evidence: dict[str, object],
) -> FailureClassification:
    decision = str(outcome.get("decision", "release_outcome_unknown"))
    if decision in ("release_outcome_healthy", "release_outcome_unknown"):
        # No failure to classify, or insufficient signal.
        return FailureClassification("unknown", ("unknown",), "low", {})

    categories: list[str] = []
    for signal_category in _regressed(telemetry):
        mapped = _SIGNAL_FAILURE.get(signal_category)
        if mapped:
            categories.append(mapped)

    missing = {str(m) for m in cast("list[object]", evidence.get("missing", []))}
    if "validation_proof" in missing:
        categories.append("validation_gap")

    # Reason codes from the outcome refine the picture.
    reason_codes = {str(c) for c in cast("list[object]", outcome.get("reason_codes", []))}
    if "POST_RELEASE_SECURITY_REGRESSION" in reason_codes:
        categories.append("validation_gap")
    if "POST_RELEASE_ERROR_SPIKE" in reason_codes and "error_rate_regression" not in categories:
        categories.append("error_rate_regression")

    categories = list(dict.fromkeys(categories)) or ["unknown"]
    primary = categories[0]
    confidence = "high" if len(categories) >= 2 and primary != "unknown" else "medium"
    if primary == "unknown":
        confidence = "low"

    evidence_hashes: dict[str, str] = {}
    tel_id = telemetry.get("telemetry_id")
    if isinstance(tel_id, str) and tel_id:
        evidence_hashes["telemetry_id"] = tel_id
    return FailureClassification(primary, tuple(categories), confidence, evidence_hashes)


def explain_failure(classification: FailureClassification) -> str:
    lines = [
        "# Change failure classification",
        "",
        f"Primary category: **{classification.primary_category}** "
        f"(confidence {classification.confidence})",
        "",
        "## Categories",
    ]
    lines += [f"- {category}" for category in classification.categories]
    lines.append("")
    return "\n".join(lines)


def failure_report_html(classification: FailureClassification) -> str:
    rows = "".join(f"<tr><td>{c}</td></tr>" for c in classification.categories)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Release failure report</title></head><body>"
        "<h1>CodeTrials release failure report</h1>"
        f"<p>Primary category: {classification.primary_category} "
        f"(confidence {classification.confidence}).</p>"
        f"<table border='1' cellpadding='6'><tr><th>Category</th></tr>{rows}</table>"
        "<p><em>Classified from local telemetry and evidence; categories only.</em></p>"
        "</body></html>\n"
    )
