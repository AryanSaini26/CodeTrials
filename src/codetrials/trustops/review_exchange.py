"""Review reuse, comparison, and portable exports for TrustOps v4.5."""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

from codetrials.exchange.common import hash_obj
from codetrials.trustops.answers import AnswerSet
from codetrials.trustops.exports import records_csv, records_json, records_markdown
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.records import AnswerEvidenceRecord


@dataclass(frozen=True, slots=True)
class ReviewComparison:
    """Source-free comparison across reusable review answer sets."""

    ranked: tuple[dict[str, object], ...]
    recommendation: str

    def to_public_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "schema_version": "4.5",
            "ranked": list(self.ranked),
            "recommendation": self.recommendation,
            "privacy": "source-free review comparison; no vendor or buyer private data",
        }
        assert_trustops_public_artifact(payload, source="trustops-review-comparison.json")
        return payload


def compare_answer_sets(answer_sets: dict[str, AnswerSet]) -> ReviewComparison:
    """Rank source-free answer sets by verified coverage and unsupported gaps."""

    rows: list[dict[str, object]] = []
    for label, answer_set in sorted(answer_sets.items()):
        verified = int(answer_set.summary.get("verified", 0))
        limited = int(answer_set.summary.get("verified_with_limitations", 0))
        unsupported = int(answer_set.summary.get("unsupported", 0))
        stale = int(answer_set.summary.get("stale", 0))
        conflicting = int(answer_set.summary.get("conflicting", 0))
        total = sum(answer_set.summary.values()) or 1
        support_rate = round((verified + limited) / total, 4)
        risk_count = unsupported + stale + conflicting
        rows.append(
            {
                "review_label": label,
                "support_rate": support_rate,
                "verified_count": verified,
                "limited_count": limited,
                "risk_count": risk_count,
                "unsupported_count": unsupported,
                "stale_count": stale,
                "conflicting_count": conflicting,
            }
        )
    ranked = tuple(
        sorted(
            rows,
            key=_comparison_sort_key,
        )
    )
    recommendation = "none"
    if ranked and _object_to_float(ranked[0].get("support_rate", 0.0)) > 0:
        recommendation = str(ranked[0]["review_label"])
    result = ReviewComparison(ranked=ranked, recommendation=recommendation)
    result.to_public_dict()
    return result


def reusable_record_index(records: list[AnswerEvidenceRecord]) -> dict[str, object]:
    """Index reusable answer records by requirement ID and record hash."""

    payload: dict[str, object] = {
        "schema_version": "4.5",
        "records": [
            {
                "requirement_id": record.requirement_id,
                "support_status": record.support_status,
                "record_hash": hash_obj(record.to_public_dict()),
                "freshness_bucket": record.freshness_bucket,
            }
            for record in records
        ],
        "privacy": "source-free reusable record index; hashes and statuses only",
    }
    assert_trustops_public_artifact(payload, source="trustops-reusable-record-index.json")
    return payload


def export_review_package(records: list[AnswerEvidenceRecord], out: Path) -> Path:
    """Write a source-free JSON/CSV/Markdown/DOCX/XLSX/ZIP review package."""

    out.mkdir(parents=True, exist_ok=True)
    files = {
        "answer-records.json": records_json(records).encode("utf-8"),
        "answer-records.csv": records_csv(records).encode("utf-8"),
        "answer-records.md": records_markdown(records).encode("utf-8"),
        "answer-records.docx": _minimal_docx(records_markdown(records)),
        "answer-records.xlsx": _minimal_xlsx(records),
    }
    for name, data in files.items():
        (out / name).write_bytes(data)
    archive = out / "trustops-review-package.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return out


def _minimal_docx(markdown: str) -> bytes:
    document = (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>"
        "<w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'>"
        "<w:body><w:p><w:r><w:t>"
        + _xml_escape(markdown.replace("\n", " "))
        + "</w:t></w:r></w:p></w:body></w:document>"
    )
    return _zip_bytes(
        {
            "[Content_Types].xml": (
                b"<?xml version='1.0' encoding='UTF-8'?>"
                b"<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
                b"<Default Extension='xml' ContentType='application/xml'/>"
                b"<Override PartName='/word/document.xml' "
                b"ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'/>"
                b"</Types>"
            ),
            "word/document.xml": document.encode("utf-8"),
        }
    )


def _minimal_xlsx(records: list[AnswerEvidenceRecord]) -> bytes:
    rows = ["<row><c><v>requirement_id</v></c><c><v>support_status</v></c></row>"]
    for record in records:
        rows.append(
            "<row><c><v>"
            + _xml_escape(record.requirement_id)
            + "</v></c><c><v>"
            + _xml_escape(record.support_status)
            + "</v></c></row>"
        )
    sheet = (
        "<?xml version='1.0' encoding='UTF-8'?>"
        "<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>"
        "<sheetData>"
        + "".join(rows)
        + "</sheetData></worksheet>"
    )
    return _zip_bytes(
        {
            "[Content_Types].xml": (
                b"<?xml version='1.0' encoding='UTF-8'?>"
                b"<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
                b"<Default Extension='xml' ContentType='application/xml'/>"
                b"<Override PartName='/xl/worksheets/sheet1.xml' "
                b"ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'/>"
                b"</Types>"
            ),
            "xl/worksheets/sheet1.xml": sheet.encode("utf-8"),
        }
    )


def _zip_bytes(files: dict[str, bytes]) -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in sorted(files.items()):
            zf.writestr(name, data)
    return stream.getvalue()


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def comparison_csv(comparison: ReviewComparison) -> str:
    """Render a source-free comparison CSV."""

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "review_label",
            "support_rate",
            "verified_count",
            "limited_count",
            "risk_count",
        ],
    )
    writer.writeheader()
    for row in comparison.ranked:
        writer.writerow({key: row[key] for key in writer.fieldnames})
    document = output.getvalue()
    assert_trustops_public_artifact(document, source="trustops-review-comparison.csv")
    return document


def _comparison_sort_key(item: dict[str, object]) -> tuple[float, int, str]:
    return (
        -_object_to_float(item.get("support_rate", 0.0)),
        _object_to_int(item.get("risk_count", 0)),
        str(item.get("review_label", "")),
    )


def _object_to_float(value: object) -> float:
    if isinstance(value, int | float | str):
        return float(value)
    return 0.0


def _object_to_int(value: object) -> int:
    if isinstance(value, int | float | str):
        return int(value)
    return 0
