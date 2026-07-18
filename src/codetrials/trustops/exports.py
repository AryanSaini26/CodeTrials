"""Source-free TrustOps trust-center and review-room exports."""

from __future__ import annotations

import csv
import io
import json

from codetrials.trustops.answers import AnswerSet
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.records import AnswerEvidenceRecord


def trust_center_summary(answer_set: AnswerSet) -> dict[str, object]:
    """Return a source-free trust-center summary."""

    payload: dict[str, object] = {
        "schema_version": "4.5",
        "artifact": "trust_center_summary",
        "answer_summary": answer_set.summary,
        "support_statuses": sorted(answer_set.summary),
        "freshness_note": "freshness shown per answer evidence record",
        "limitations": ["fixture/local-first TrustOps preview"],
        "privacy": "source-free trust center summary; private review inputs excluded",
    }
    assert_trustops_public_artifact(payload, source="trustops-trust-center-summary.json")
    return payload


def records_markdown(records: list[AnswerEvidenceRecord]) -> str:
    """Render answer records as source-free Markdown."""

    lines = [
        "# TrustOps answer evidence records",
        "",
        "| Requirement | Support | Freshness | Proof |",
        "| --- | --- | --- | --- |",
    ]
    for record in records:
        lines.append(
            f"| {record.requirement_id} | {record.support_status} | "
            f"{record.freshness_bucket} | {record.signature_algorithm} |"
        )
    lines.append("")
    document = "\n".join(lines)
    assert_trustops_public_artifact(document, source="trustops-records.md")
    return document


def records_csv(records: list[AnswerEvidenceRecord]) -> str:
    """Render answer records as source-free CSV."""

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["requirement_id", "support_status", "freshness_bucket", "proof_status"],
    )
    writer.writeheader()
    for record in records:
        writer.writerow(
            {
                "requirement_id": record.requirement_id,
                "support_status": record.support_status,
                "freshness_bucket": record.freshness_bucket,
                "proof_status": record.signature_algorithm,
            }
        )
    document = output.getvalue()
    assert_trustops_public_artifact(document, source="trustops-records.csv")
    return document


def records_json(records: list[AnswerEvidenceRecord]) -> str:
    """Render answer records as sorted source-free JSON."""

    payload = [record.to_public_dict() for record in records]
    document = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    assert_trustops_public_artifact(document, source="trustops-records.json")
    return document

