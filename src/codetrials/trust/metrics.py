"""Trust Center metrics (Phase 27).

Builds public-safe Trust Center metrics from the local workspace, clearly labeled ``local_demo``. No
fake production/customer/revenue metrics, no individual developer metrics.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import cast

from codetrials.trust.store import list_records, load_latest

METRIC_FIELDS: tuple[str, ...] = (
    "evidence_items_indexed",
    "proofs_verified",
    "controls_evaluated",
    "controls_satisfied",
    "controls_partial",
    "controls_missing",
    "frameworks_mapped",
    "questionnaires_generated",
    "questionnaire_answers_supported",
    "questionnaire_answers_unsupported",
    "trust_centers_generated",
    "audit_packages_generated",
    "gaps_detected",
    "gaps_resolved",
    "exceptions_active",
)


def _load(repo_root: Path, name: str) -> dict[str, object]:
    raw = load_latest(repo_root, name)
    return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}


def build_metrics(repo_root: Path) -> dict[str, object]:
    index = _load(repo_root, "evidence-index.json")
    evaluation = _load(repo_root, "control-evaluation.json")
    framework = _load(repo_root, "framework-map.json")
    questionnaire = _load(repo_root, "questionnaire.json")
    answers = _load(repo_root, "questionnaire-answers-json.json")
    gaps = _load(repo_root, "gap-analysis.json")
    status_counts = cast("dict[str, int]", evaluation.get("status_counts", {}) or {})
    exception_records = list_records(repo_root, "exceptions")
    active_exceptions = 0
    for record in exception_records:
        if isinstance(record, dict) and cast(
            "dict[str, object]", record).get("status") == "active":
            active_exceptions += 1
    trust_center_present = (
        1 if (load_latest(repo_root, "trust-center.html") is not None) else 0)

    metrics: dict[str, object] = {
        "schema_version": "1.0",
        "kind": "trust_metrics",
        "mode": "local_demo",
        "evidence_items_indexed": index.get("evidence_count", 0),
        "proofs_verified": index.get("valid_proofs", 0),
        "controls_evaluated": evaluation.get("control_count", 0),
        "controls_satisfied": status_counts.get("satisfied", 0),
        "controls_partial": status_counts.get("partial", 0),
        "controls_missing": status_counts.get("missing", 0),
        "frameworks_mapped": 1 if framework else 0,
        "questionnaires_generated": 1 if questionnaire else 0,
        "questionnaire_answers_supported": answers.get("supported", 0),
        "questionnaire_answers_unsupported": answers.get("unsupported", 0),
        "trust_centers_generated": trust_center_present,
        "audit_packages_generated": 0,
        "gaps_detected": gaps.get("gap_count", 0),
        "gaps_resolved": 0,
        "exceptions_active": active_exceptions,
    }
    return metrics


def render_metrics_html(metrics: dict[str, object]) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in metrics.items())
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Trust Center metrics (local demo)</title></head><body>"
        "<h1>CodeTrials Trust Center metrics</h1>"
        "<p><strong>Mode: local demo.</strong> Fixture data only; not production or customer "
        "metrics.</p>"
        f"<table border='1' cellpadding='6'>{rows}</table>"
        "</body></html>\n")
