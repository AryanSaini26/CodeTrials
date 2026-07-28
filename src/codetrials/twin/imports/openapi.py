"""Conservative OpenAPI draft importer."""

from __future__ import annotations

from typing import cast

from codetrials.twin.imports.common import anonymous_category, artifact_hash
from codetrials.twin.imports.models import DraftTransition, ModelImportDraft

HTTP_METHODS = frozenset({"get", "put", "post", "delete", "patch", "head", "options", "trace"})


def import_openapi(document: dict[str, object]) -> ModelImportDraft:
    paths = document.get("paths", {})
    if not isinstance(paths, dict):
        raise ValueError("OpenAPI paths must be an object")
    typed_paths = cast("dict[str, object]", paths)
    transitions: list[DraftTransition] = []
    response_constraints: set[str] = set()
    for path_index, (_, raw_path_item) in enumerate(sorted(typed_paths.items())):
        if not isinstance(raw_path_item, dict):
            continue
        path_item = cast("dict[str, object]", raw_path_item)
        for method, raw_operation in sorted(path_item.items()):
            if method.lower() not in HTTP_METHODS or not isinstance(raw_operation, dict):
                continue
            operation = cast("dict[str, object]", raw_operation)
            parameters = operation.get("parameters", [])
            parameter_text = str(parameters).lower()
            responses = operation.get("responses", {})
            if isinstance(responses, dict):
                typed_responses = cast("dict[str, object]", responses)
                for code in typed_responses:
                    category = "default" if code == "default" else f"{str(code)[:1]}xx"
                    response_constraints.add(f"response_category:{category}")
            preconditions: list[str] = []
            if "if-match" in parameter_text or "etag" in parameter_text:
                preconditions.append("conditional_request")
            if operation.get("x-idempotent") is True:
                preconditions.append("declared_idempotency")
            transitions.append(
                DraftTransition(
                    transition_category=f"http_{method.lower()}_{path_index}",
                    participant_category="http_api",
                    resource_category=anonymous_category("resource", path_index),
                    effect_category=(
                        "read_only" if method.lower() in {"get", "head", "options"} else "write"
                    ),
                    precondition_categories=tuple(preconditions),
                    limitation_categories=("generated_from_openapi_requires_review",),
                )
            )
    return ModelImportDraft(
        import_type="openapi",
        artifact_hash=artifact_hash(document),
        participant_categories=("http_api",),
        resource_categories=tuple(
            sorted({item.resource_category for item in transitions})
        ),
        transitions=tuple(transitions),
        constraints=tuple(sorted(response_constraints)),
        limitations=(
            "draft_inference_only",
            "server_behavior_not_proven",
            "requires_human_review",
        ),
    )
