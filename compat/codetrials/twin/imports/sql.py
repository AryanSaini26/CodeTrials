"""Approved SQL schema-summary draft import."""

from __future__ import annotations

from typing import cast

from codetrials.twin.imports.common import anonymous_category, artifact_hash
from codetrials.twin.imports.models import ModelImportDraft


def import_sql_summary(document: dict[str, object]) -> ModelImportDraft:
    if document.get("approved_summary") is not True:
        raise ValueError("SQL import requires an approved schema summary")
    raw_tables = document.get("tables", [])
    if not isinstance(raw_tables, list):
        raise ValueError("SQL summary tables must be an array")
    tables = cast("list[object]", raw_tables)
    resources: list[str] = []
    constraints: set[str] = set()
    for index, raw_table in enumerate(tables):
        if not isinstance(raw_table, dict):
            continue
        table = cast("dict[str, object]", raw_table)
        resources.append(anonymous_category("table", table.get("category", index)))
        if table.get("primary_key") is True:
            constraints.add("primary_key")
        if table.get("unique_constraint") is True:
            constraints.add("unique_constraint")
        if table.get("version_column") is True:
            constraints.add("optimistic_concurrency")
    return ModelImportDraft(
        import_type="sql_summary",
        artifact_hash=artifact_hash(document),
        participant_categories=("sql_database",),
        resource_categories=tuple(sorted(resources)),
        constraints=tuple(sorted(constraints)),
        limitations=("schema_summary_only", "data_values_excluded", "requires_human_review"),
    )
