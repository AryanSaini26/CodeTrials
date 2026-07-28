"""Conservative AsyncAPI draft importer."""

from __future__ import annotations

from typing import cast

from codetrials.twin.imports.common import anonymous_category, artifact_hash
from codetrials.twin.imports.models import DraftTransition, ModelImportDraft


def import_asyncapi(document: dict[str, object]) -> ModelImportDraft:
    channels = document.get("channels", {})
    if not isinstance(channels, dict):
        raise ValueError("AsyncAPI channels must be an object")
    typed_channels = cast("dict[str, object]", channels)
    transitions: list[DraftTransition] = []
    for index, (_, raw_channel) in enumerate(sorted(typed_channels.items())):
        if not isinstance(raw_channel, dict):
            continue
        channel = cast("dict[str, object]", raw_channel)
        for operation in ("publish", "subscribe"):
            if operation not in channel:
                continue
            transitions.append(
                DraftTransition(
                    transition_category=f"message_{operation}_{index}",
                    participant_category="message_broker",
                    resource_category=anonymous_category("channel", index),
                    effect_category="message_write" if operation == "publish" else "message_read",
                    limitation_categories=(
                        "delivery_order_unknown",
                        "generated_from_asyncapi_requires_review",
                    ),
                )
            )
    return ModelImportDraft(
        import_type="asyncapi",
        artifact_hash=artifact_hash(document),
        participant_categories=("message_broker",),
        resource_categories=tuple(
            sorted({item.resource_category for item in transitions})
        ),
        transitions=tuple(transitions),
        limitations=(
            "delivery_guarantees_require_participant_contract",
            "requires_human_review",
        ),
    )
