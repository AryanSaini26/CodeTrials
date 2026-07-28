"""Kubernetes and deployment fixture draft import."""

from __future__ import annotations

from codetrials.twin.imports.common import anonymous_category, artifact_hash
from codetrials.twin.imports.models import DraftTransition, ModelImportDraft

ALLOWED_KINDS = frozenset({"Deployment", "StatefulSet", "DaemonSet", "Job", "Service"})


def import_kubernetes_fixture(document: dict[str, object]) -> ModelImportDraft:
    kind = str(document.get("kind", "Unknown"))
    if kind not in ALLOWED_KINDS:
        raise ValueError("unsupported Kubernetes fixture kind")
    resource = anonymous_category("workload", {"kind": kind, "schema": "fixture"})
    transitions = (
        DraftTransition(
            transition_category=f"kubernetes_{kind.lower()}_update",
            participant_category="kubernetes_control_plane",
            resource_category=resource,
            effect_category="conditionally_idempotent_write",
            precondition_categories=("resource_version",),
            limitation_categories=("fixture_projection_only",),
        ),
    )
    return ModelImportDraft(
        import_type="kubernetes",
        artifact_hash=artifact_hash(document),
        participant_categories=("kubernetes_control_plane",),
        resource_categories=(resource,),
        transitions=transitions,
        constraints=("resource_version", "bounded_replicas"),
        limitations=("live_cluster_not_observed", "requires_human_review"),
    )
