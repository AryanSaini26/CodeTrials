"""Source-free underwriting evidence graph and package artifacts."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Literal, cast, get_args

from pydantic import BaseModel, ConfigDict, Field

from codetrials.underwriting.exposure import UnderwritingExposureProfile
from codetrials.underwriting.incidents import SignedIncidentHistoryProfile
from codetrials.underwriting.models import EvidenceStatus, SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact
from codetrials.underwriting.submission import AgentRiskSubmission

EvidenceKind = Literal[
    "auditops_technical_testing_record",
    "trustops_answer_evidence_record",
    "agent_passport",
    "continuous_assurance_contract",
    "continuous_assurance_signal",
    "underwriting_exposure_record",
    "underwriting_incident_profile",
    "identity_record",
    "mcp_trust_record",
    "github_ci_assurance_record",
    "privacy_result",
    "conformance_result",
]

EvidenceRelationshipKind = Literal[
    "supports",
    "partially_supports",
    "contradicts",
    "expired_for",
    "missing_for",
    "limited_by",
    "independently_reviewed_by",
    "derived_from",
    "superseded_by",
    "affected_by_incident",
    "affected_by_dependency",
]

EvidenceRequestKind = Literal[
    "updated_test",
    "updated_passport",
    "clarification",
    "incident_information",
    "dependency_information",
    "control_demonstration",
    "independent_reviewer_judgment",
    "remediation_evidence",
]

EvidenceConflictKind = Literal[
    "authority_scope_conflict",
    "recent_breach_conflict",
    "incident_history_conflict",
    "agent_version_scope_conflict",
    "stale_trustops_evidence",
    "dependency_observation_conflict",
]

EvidenceQualityLevel = Literal["high", "medium", "low", "insufficient"]

EVIDENCE_KINDS: tuple[EvidenceKind, ...] = get_args(EvidenceKind)
EVIDENCE_RELATIONSHIPS: tuple[EvidenceRelationshipKind, ...] = get_args(EvidenceRelationshipKind)


class EvidenceQuality(BaseModel):
    """Source-free quality projection for one evidence item."""

    model_config = ConfigDict(extra="forbid")

    integrity: EvidenceStatus
    freshness: EvidenceStatus
    scope_match: EvidenceStatus
    subject_match: EvidenceStatus
    independence: EvidenceStatus
    test_realism: EvidenceStatus
    reviewer_status: EvidenceStatus
    completeness: EvidenceStatus
    conflict_status: EvidenceStatus
    fixture_vs_observed_provenance: EvidenceStatus
    score: int
    level: EvidenceQualityLevel
    limitations: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)


class UnderwritingEvidenceNode(SourceFreeUnderwritingModel):
    """Source-free evidence node consumed by the underwriting graph."""

    evidence_id: str
    evidence_kind: EvidenceKind
    subject_id: str
    scope_hash: str
    status: EvidenceStatus
    quality: EvidenceQuality
    source_hash: str
    observed_bucket: Literal["fixture", "synthetic", "observed", "unknown"] = "fixture"
    artifact_hashes: list[str] = Field(default_factory=list)
    claims: dict[str, object] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-evidence-node.json")
        return payload


class UnderwritingEvidenceEdge(SourceFreeUnderwritingModel):
    """Typed source-free relationship between two evidence nodes or obligations."""

    edge_id: str
    relationship: EvidenceRelationshipKind
    from_id: str
    to_id: str
    strength: Literal["strong", "moderate", "weak"] = "moderate"
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-evidence-edge.json")
        return payload


class EvidenceConflict(SourceFreeUnderwritingModel):
    """Conflict summary without raw source material."""

    conflict_id: str
    conflict_kind: EvidenceConflictKind
    severity: Literal["medium", "high", "critical"]
    evidence_ids: list[str]
    summary: str
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-evidence-conflict.json")
        return payload


class EvidenceRequest(SourceFreeUnderwritingModel):
    """Requested follow-up evidence category."""

    request_id: str
    request_kind: EvidenceRequestKind
    priority: Literal["low", "medium", "high", "critical"]
    related_evidence_ids: list[str]
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-evidence-request.json")
        return payload


class UnderwritingEvidenceGraph(SourceFreeUnderwritingModel):
    """Source-free underwriting evidence graph."""

    graph_id: str
    submission_id: str
    subject_id: str
    nodes: list[dict[str, object]]
    edges: list[dict[str, object]]
    conflicts: list[dict[str, object]]
    missing_required_kinds: list[str]
    limitations: list[str]
    graph_hash: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-evidence-graph.json")
        return payload


class UnderwritingEvidencePackage(SourceFreeUnderwritingModel):
    """Source-free underwriting evidence package with a signed manifest."""

    package_id: str
    submission_id: str
    subject_id: str
    submission: dict[str, object]
    exposure_profile: dict[str, object] | None
    incident_profile: dict[str, object] | None
    evidence_graph: dict[str, object]
    testing_record_count: int
    conflicts: list[dict[str, object]]
    evidence_requests: list[dict[str, object]]
    limitations: list[str]
    verification_instructions: list[str]
    manifest_hash: str
    signature_algorithm: Literal["fixture-sha256"] = "fixture-sha256"
    signature: str
    certification_claim: Literal[False] = False
    insurability_claim: Literal[False] = False
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-evidence-package.json")
        return payload


def adapt_underwriting_evidence(record: Mapping[str, object]) -> UnderwritingEvidenceNode:
    """Convert a supported CodeTrials artifact projection into an evidence node."""

    kind = _evidence_kind(str(record.get("evidence_kind", record.get("record_category", ""))))
    subject_id = _public_id(record.get("subject_id", record.get("agent_id", "subject-anon-001")))
    scope_hash = _public_hash(record.get("scope_hash")) or _hash_obj(
        {
            "subject_id": subject_id,
            "kind": kind,
            "scope_category": record.get("scope_category", "underwriting_review"),
        }
    )
    status = _evidence_status(record.get("status", record.get("evidence_status", "verified")))
    source_hash = _public_hash(record.get("source_hash", record.get("record_hash"))) or _hash_obj(
        _redacted_public_projection(record)
    )
    claims = _public_claims(record)
    quality_record = dict(record)
    quality_record.update({"status": status, "evidence_kind": kind})
    quality = evaluate_evidence_quality(quality_record)
    node = UnderwritingEvidenceNode(
        evidence_id=_public_id(record.get("evidence_id"))
        if record.get("evidence_id") is not None
        else f"evidence-{kind}-{source_hash.removeprefix('sha256:')[:12]}",
        evidence_kind=kind,
        subject_id=subject_id,
        scope_hash=scope_hash,
        status=status,
        quality=quality,
        source_hash=source_hash,
        observed_bucket=_observed_bucket(record.get("observed_bucket", record.get("label"))),
        artifact_hashes=sorted(
            {
                item
                for item in _string_list(record.get("artifact_hashes", []))
                if item.startswith("sha256:")
            }
        ),
        claims=claims,
        limitations=_string_list(record.get("limitations", [])),
    )
    node.to_public_dict()
    return node


def adapt_many_underwriting_evidence(
    records: Iterable[Mapping[str, object]],
) -> list[UnderwritingEvidenceNode]:
    """Adapt multiple source-free evidence projections in deterministic order."""

    return sorted(
        (adapt_underwriting_evidence(record) for record in records),
        key=lambda node: (node.evidence_kind, node.evidence_id),
    )


def evaluate_evidence_quality(record: Mapping[str, object]) -> EvidenceQuality:
    """Evaluate source-free evidence quality across the required dimensions."""

    statuses: dict[str, EvidenceStatus] = {
        "integrity": _quality_status(record, "integrity", default="verified"),
        "freshness": _quality_status(record, "freshness", default=_freshness_default(record)),
        "scope_match": _quality_status(record, "scope_match", default="verified"),
        "subject_match": _quality_status(record, "subject_match", default="verified"),
        "independence": _quality_status(
            record,
            "independence",
            default=_independence_default(record),
        ),
        "test_realism": _quality_status(record, "test_realism", default=_realism_default(record)),
        "reviewer_status": _quality_status(
            record,
            "reviewer_status",
            default=_review_default(record),
        ),
        "completeness": _quality_status(record, "completeness", default="verified"),
        "conflict_status": _quality_status(record, "conflict_status", default="verified"),
        "fixture_vs_observed_provenance": _quality_status(
            record,
            "fixture_vs_observed_provenance",
            default=_provenance_default(record),
        ),
    }
    score = round(sum(_status_score(status) for status in statuses.values()) / len(statuses))
    limitations = [
        dimension
        for dimension, status in statuses.items()
        if status
        in {"verified_with_limitations", "partially_verified", "stale", "missing", "invalid"}
    ]
    reason_codes = ["UNDERWRITING_TECHNICAL_FACTS_ONLY"]
    if any(status == "conflicting" for status in statuses.values()):
        reason_codes.append("UNDERWRITING_EVIDENCE_CONFLICTING")
    if any(status == "stale" for status in statuses.values()):
        reason_codes.append("UNDERWRITING_EVIDENCE_STALE")
    if any(status == "missing" for status in statuses.values()):
        reason_codes.append("UNDERWRITING_EVIDENCE_MISSING")
    quality = EvidenceQuality(
        integrity=statuses["integrity"],
        freshness=statuses["freshness"],
        scope_match=statuses["scope_match"],
        subject_match=statuses["subject_match"],
        independence=statuses["independence"],
        test_realism=statuses["test_realism"],
        reviewer_status=statuses["reviewer_status"],
        completeness=statuses["completeness"],
        conflict_status=statuses["conflict_status"],
        fixture_vs_observed_provenance=statuses["fixture_vs_observed_provenance"],
        score=score,
        level=_quality_level(score),
        limitations=limitations,
        reason_codes=reason_codes,
    )
    assert_underwriting_public_artifact(
        quality.model_dump(mode="json"), source="underwriting-evidence-quality.json"
    )
    return quality


def build_underwriting_evidence_graph(
    *,
    submission: AgentRiskSubmission,
    evidence_records: Sequence[Mapping[str, object]],
    exposure_profile: UnderwritingExposureProfile | None = None,
    incident_profile: SignedIncidentHistoryProfile | None = None,
    required_kinds: Sequence[EvidenceKind] | None = None,
) -> UnderwritingEvidenceGraph:
    """Build the source-free underwriting evidence graph."""

    subject_id = _subject_id(submission)
    seed_records: list[Mapping[str, object]] = list(evidence_records)
    if exposure_profile is not None:
        seed_records.append(
            {
                "evidence_kind": "underwriting_exposure_record",
                "subject_id": subject_id,
                "scope_hash": exposure_profile.source_graph_hash
                or _hash_obj({"exposure_profile_id": exposure_profile.exposure_profile_id}),
                "status": "verified_with_limitations",
                "source_hash": _hash_obj(exposure_profile.to_public_dict()),
                "observed_bucket": exposure_profile.label,
                "claims": {
                    "operational_authority": exposure_profile.operational_authority,
                    "dependency_categories": [
                        str(item.get("dependency_category", "unknown"))
                        for item in exposure_profile.dependencies
                    ],
                },
                "limitations": exposure_profile.reason_codes,
            }
        )
    if incident_profile is not None:
        seed_records.append(
            {
                "evidence_kind": "underwriting_incident_profile",
                "subject_id": subject_id,
                "scope_hash": incident_profile.record_hash,
                "status": "verified_with_limitations",
                "source_hash": incident_profile.record_hash,
                "observed_bucket": incident_profile.label,
                "claims": {
                    "incident_count": incident_profile.incident_count,
                    "near_miss_count": incident_profile.near_miss_count,
                },
                "limitations": sorted(
                    {
                        *incident_profile.reason_codes,
                        incident_profile.causation_boundary,
                    }
                ),
            }
        )
    nodes = adapt_many_underwriting_evidence(seed_records)
    missing = _missing_required_kinds(nodes, required_kinds)
    edges = _build_graph_edges(nodes, missing)
    conflicts = detect_evidence_conflicts(submission=submission, nodes=nodes)
    if conflicts:
        conflict_index = "evidence-conflicts"
        for conflict in conflicts:
            for evidence_id in conflict.evidence_ids:
                edges.append(
                    _edge(
                        from_id=evidence_id,
                        to_id=conflict_index,
                        relationship="contradicts",
                        strength="strong" if conflict.severity == "critical" else "moderate",
                    )
                )
    node_payloads = [node.to_public_dict() for node in nodes]
    edge_payloads = [edge.to_public_dict() for edge in edges]
    conflict_payloads = [conflict.to_public_dict() for conflict in conflicts]
    graph_payload: dict[str, object] = {
        "submission_id": submission.submission_id,
        "subject_id": subject_id,
        "nodes": node_payloads,
        "edges": edge_payloads,
        "conflicts": conflict_payloads,
        "missing_required_kinds": missing,
    }
    graph_hash = _hash_obj(graph_payload)
    graph = UnderwritingEvidenceGraph(
        graph_id=f"evidence-graph-{graph_hash.removeprefix('sha256:')[:12]}",
        submission_id=submission.submission_id,
        subject_id=subject_id,
        nodes=node_payloads,
        edges=edge_payloads,
        conflicts=conflict_payloads,
        missing_required_kinds=missing,
        limitations=_graph_limitations(nodes, conflicts, missing),
        graph_hash=graph_hash,
    )
    graph.to_public_dict()
    return graph


def detect_evidence_conflicts(
    *,
    submission: AgentRiskSubmission,
    nodes: Sequence[UnderwritingEvidenceNode],
) -> list[EvidenceConflict]:
    """Detect deterministic underwriting evidence conflicts."""

    conflicts: list[EvidenceConflict] = []
    node_by_kind = _nodes_by_kind(nodes)
    passport = _first(node_by_kind.get("agent_passport", []))
    if passport is not None:
        claimed_authority = str(
            submission.delegated_authority.get("authority_category", "unknown")
        )
        passport_authority = str(passport.claims.get("authority_category", "unknown"))
        if _authority_rank(passport_authority) > _authority_rank(claimed_authority):
            conflicts.append(
                _conflict(
                    "authority_scope_conflict",
                    "high",
                    [passport.evidence_id],
                    "submission authority category is narrower than Passport authority evidence",
                    ["UNDERWRITING_SCOPE_MISMATCH", "UNDERWRITING_EVIDENCE_CONFLICTING"],
                )
            )
    for signal in node_by_kind.get("continuous_assurance_signal", []):
        if str(signal.claims.get("recent_breach", "false")).lower() == "true":
            conflicts.append(
                _conflict(
                    "recent_breach_conflict",
                    "critical",
                    [signal.evidence_id],
                    "recent assurance signal conflicts with verified technical evidence",
                    ["UNDERWRITING_EVIDENCE_CONFLICTING"],
                )
            )
    incident_claim = str(submission.incident_history.get("incident_history_claim", "")).lower()
    incident_profile = _first(node_by_kind.get("underwriting_incident_profile", []))
    if incident_claim in {"none", "no_incidents", "no_known_incidents"} and incident_profile:
        incident_count = _int_claim(incident_profile.claims.get("incident_count"))
        near_miss_count = _int_claim(incident_profile.claims.get("near_miss_count"))
        if incident_count or near_miss_count:
            conflicts.append(
                _conflict(
                    "incident_history_conflict",
                    "high",
                    [incident_profile.evidence_id],
                    "no-incident submission claim conflicts with incident-history evidence",
                    [
                        "UNDERWRITING_INCIDENT_HISTORY_INCOMPLETE",
                        "UNDERWRITING_EVIDENCE_CONFLICTING",
                    ],
                )
            )
    agent_version = str(submission.subject_agent.get("agent_version_hash", ""))
    for node in nodes:
        tested_version = node.claims.get("tested_agent_version_hash")
        if isinstance(tested_version, str) and tested_version and tested_version != agent_version:
            conflicts.append(
                _conflict(
                    "agent_version_scope_conflict",
                    "high",
                    [node.evidence_id],
                    "evidence scope references a different agent release hash",
                    ["UNDERWRITING_SCOPE_MISMATCH", "UNDERWRITING_EVIDENCE_CONFLICTING"],
                )
            )
            break
    for trustops in node_by_kind.get("trustops_answer_evidence_record", []):
        if trustops.quality.freshness == "stale" or trustops.status == "stale":
            conflicts.append(
                _conflict(
                    "stale_trustops_evidence",
                    "medium",
                    [trustops.evidence_id],
                    "TrustOps answer evidence is stale for underwriting reliance",
                    ["UNDERWRITING_EVIDENCE_STALE"],
                )
            )
    exposure = _first(node_by_kind.get("underwriting_exposure_record", []))
    if exposure is not None:
        claimed_dependencies = set(
            _string_list(submission.dependencies.get("dependency_categories", []))
        )
        observed_dependencies = set(_string_list(exposure.claims.get("dependency_categories", [])))
        if observed_dependencies - claimed_dependencies:
            conflicts.append(
                _conflict(
                    "dependency_observation_conflict",
                    "high",
                    [exposure.evidence_id],
                    "observed dependency categories exceed the submitted dependency claim",
                    ["UNDERWRITING_DEPENDENCY_UNKNOWN", "UNDERWRITING_EVIDENCE_CONFLICTING"],
                )
            )
    for conflict in conflicts:
        conflict.to_public_dict()
    return conflicts


def generate_evidence_requests(
    graph: UnderwritingEvidenceGraph,
) -> list[EvidenceRequest]:
    """Generate deterministic evidence follow-up requests from graph state."""

    requests: list[EvidenceRequest] = []
    missing = set(graph.missing_required_kinds)
    conflict_kinds = {
        str(conflict.get("conflict_kind", ""))
        for conflict in graph.conflicts
    }
    if "auditops_technical_testing_record" in missing:
        requests.append(
            _request("updated_test", "critical", [], ["UNDERWRITING_TEST_RECORD_INVALID"])
        )
    if "agent_passport" in missing:
        requests.append(_request("updated_passport", "high", [], ["UNDERWRITING_EVIDENCE_MISSING"]))
    if graph.conflicts:
        requests.append(
            _request(
                "clarification",
                "high",
                _conflict_evidence_ids(graph.conflicts),
                ["UNDERWRITING_EVIDENCE_CONFLICTING"],
            )
        )
    if "underwriting_incident_profile" in missing or "incident_history_conflict" in conflict_kinds:
        requests.append(
            _request(
                "incident_information",
                "high",
                _conflict_evidence_ids(graph.conflicts),
                ["UNDERWRITING_INCIDENT_HISTORY_INCOMPLETE"],
            )
        )
    if (
        "underwriting_exposure_record" in missing
        or "dependency_observation_conflict" in conflict_kinds
    ):
        requests.append(
            _request(
                "dependency_information",
                "high",
                _conflict_evidence_ids(graph.conflicts),
                ["UNDERWRITING_DEPENDENCY_UNKNOWN"],
            )
        )
    if _has_low_quality(graph):
        requests.append(
            _request(
                "control_demonstration",
                "medium",
                _low_quality_ids(graph),
                ["UNDERWRITING_EVIDENCE_MISSING"],
            )
        )
    if not _has_independent_review(graph):
        requests.append(
            _request(
                "independent_reviewer_judgment",
                "medium",
                [],
                ["UNDERWRITING_HUMAN_EVIDENCE_REQUIRED"],
            )
        )
    if any(str(conflict.get("severity", "")) == "critical" for conflict in graph.conflicts):
        requests.append(
            _request(
                "remediation_evidence",
                "critical",
                _conflict_evidence_ids(graph.conflicts),
                ["UNDERWRITING_CONDITION_REQUIRED"],
            )
        )
    unique: dict[EvidenceRequestKind, EvidenceRequest] = {}
    for request in requests:
        unique.setdefault(request.request_kind, request)
    return list(unique.values())


def build_underwriting_evidence_package(
    *,
    submission: AgentRiskSubmission,
    graph: UnderwritingEvidenceGraph,
    exposure_profile: UnderwritingExposureProfile | None = None,
    incident_profile: SignedIncidentHistoryProfile | None = None,
) -> UnderwritingEvidencePackage:
    """Generate the source-free Underwriting Evidence Package."""

    requests = generate_evidence_requests(graph)
    submission_payload = submission.to_public_dict()
    exposure_payload = exposure_profile.to_public_dict() if exposure_profile else None
    incident_payload = incident_profile.to_public_dict() if incident_profile else None
    manifest_subject = {
        "submission_hash": _hash_obj(submission_payload),
        "exposure_hash": _hash_obj(exposure_payload) if exposure_payload else None,
        "incident_hash": _hash_obj(incident_payload) if incident_payload else None,
        "graph_hash": graph.graph_hash,
        "request_hashes": [_hash_obj(request.to_public_dict()) for request in requests],
    }
    manifest_hash = _hash_obj(manifest_subject)
    package = UnderwritingEvidencePackage(
        package_id=f"underwriting-evidence-package-{manifest_hash.removeprefix('sha256:')[:12]}",
        submission_id=submission.submission_id,
        subject_id=graph.subject_id,
        submission=submission_payload,
        exposure_profile=exposure_payload,
        incident_profile=incident_payload,
        evidence_graph=graph.to_public_dict(),
        testing_record_count=len(
            [
                node
                for node in graph.nodes
                if node.get("evidence_kind") == "auditops_technical_testing_record"
            ]
        ),
        conflicts=graph.conflicts,
        evidence_requests=[request.to_public_dict() for request in requests],
        limitations=sorted(set(submission.limitations + graph.limitations)),
        verification_instructions=[
            "verify source hashes against private workspace evidence",
            "review conflicts before relying on evidence package",
            "confirm no regulated insurance decision is encoded in this artifact",
        ],
        manifest_hash=manifest_hash,
        signature=_hash_obj({"manifest_hash": manifest_hash, "package": "underwriting-evidence"}),
    )
    package.to_public_dict()
    return package


def verify_underwriting_evidence_package(package: UnderwritingEvidencePackage) -> bool:
    """Verify the fixture signature and regulated-activity boundary."""

    expected = _hash_obj(
        {"manifest_hash": package.manifest_hash, "package": "underwriting-evidence"}
    )
    if expected != package.signature:
        return False
    if package.certification_claim or package.insurability_claim:
        return False
    try:
        package.to_public_dict()
    except ValueError:
        return False
    return True


def required_underwriting_evidence_kinds() -> tuple[EvidenceKind, ...]:
    """Return baseline evidence kinds needed for underwriting package readiness."""

    return (
        "auditops_technical_testing_record",
        "agent_passport",
        "underwriting_exposure_record",
        "underwriting_incident_profile",
        "identity_record",
        "privacy_result",
        "conformance_result",
    )


def _build_graph_edges(
    nodes: Sequence[UnderwritingEvidenceNode],
    missing: Sequence[str],
) -> list[UnderwritingEvidenceEdge]:
    edges: list[UnderwritingEvidenceEdge] = []
    for node in nodes:
        relationship: EvidenceRelationshipKind = (
            "partially_supports"
            if node.status in {"verified_with_limitations", "partially_verified"}
            else "supports"
        )
        if node.status == "stale":
            relationship = "expired_for"
        elif node.status == "missing":
            relationship = "missing_for"
        elif node.status == "conflicting":
            relationship = "contradicts"
        elif node.quality.level in {"low", "insufficient"}:
            relationship = "limited_by"
        edges.append(
            _edge(
                from_id=node.evidence_id,
                to_id="underwriting-review",
                relationship=relationship,
                strength=_edge_strength(node.quality.score),
            )
        )
        if node.evidence_kind in {
            "auditops_technical_testing_record",
            "trustops_answer_evidence_record",
        }:
            edges.append(
                _edge(
                    from_id=node.evidence_id,
                    to_id="underwriting-evidence-graph",
                    relationship="derived_from",
                    strength="moderate",
                )
            )
        if node.quality.independence == "verified":
            edges.append(
                _edge(
                    from_id=node.evidence_id,
                    to_id="independent-review",
                    relationship="independently_reviewed_by",
                    strength="strong",
                )
            )
        if node.claims.get("supersedes_evidence_id"):
            edges.append(
                _edge(
                    from_id=node.evidence_id,
                    to_id=str(node.claims["supersedes_evidence_id"]),
                    relationship="superseded_by",
                    strength="moderate",
                )
            )
        if node.evidence_kind == "underwriting_incident_profile":
            edges.append(
                _edge(
                    from_id=node.evidence_id,
                    to_id="underwriting-review",
                    relationship="affected_by_incident",
                    strength="moderate",
                )
            )
        if node.evidence_kind == "underwriting_exposure_record" and node.claims.get(
            "dependency_categories"
        ):
            edges.append(
                _edge(
                    from_id=node.evidence_id,
                    to_id="underwriting-review",
                    relationship="affected_by_dependency",
                    strength="moderate",
                )
            )
    for kind in missing:
        edges.append(
            _edge(
                from_id=f"missing-{kind}",
                to_id="underwriting-review",
                relationship="missing_for",
                strength="strong",
                reason_codes=["UNDERWRITING_EVIDENCE_MISSING"],
            )
        )
    return _dedupe_edges(edges)


def _missing_required_kinds(
    nodes: Sequence[UnderwritingEvidenceNode],
    required_kinds: Sequence[EvidenceKind] | None,
) -> list[str]:
    required = tuple(required_kinds or required_underwriting_evidence_kinds())
    present = {node.evidence_kind for node in nodes if node.status != "invalid"}
    return [kind for kind in required if kind not in present]


def _graph_limitations(
    nodes: Sequence[UnderwritingEvidenceNode],
    conflicts: Sequence[EvidenceConflict],
    missing: Sequence[str],
) -> list[str]:
    limitations = set(missing)
    for node in nodes:
        limitations.update(node.limitations)
        limitations.update(node.quality.limitations)
        if node.quality.level in {"low", "insufficient"}:
            limitations.add(f"low_quality_{node.evidence_kind}")
    for conflict in conflicts:
        limitations.add(conflict.conflict_kind)
    return sorted(limitations)


def _edge(
    *,
    from_id: str,
    to_id: str,
    relationship: EvidenceRelationshipKind,
    strength: Literal["strong", "moderate", "weak"] = "moderate",
    reason_codes: list[str] | None = None,
) -> UnderwritingEvidenceEdge:
    edge_hash = _hash_obj(
        {
            "from_id": from_id,
            "to_id": to_id,
            "relationship": relationship,
            "strength": strength,
        }
    )
    return UnderwritingEvidenceEdge(
        edge_id=f"edge-{edge_hash.removeprefix('sha256:')[:12]}",
        from_id=from_id,
        to_id=to_id,
        relationship=relationship,
        strength=strength,
        reason_codes=reason_codes or ["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
    )


def _dedupe_edges(edges: Sequence[UnderwritingEvidenceEdge]) -> list[UnderwritingEvidenceEdge]:
    unique: dict[str, UnderwritingEvidenceEdge] = {}
    for edge in edges:
        unique.setdefault(edge.edge_id, edge)
    return list(unique.values())


def _conflict(
    kind: EvidenceConflictKind,
    severity: Literal["medium", "high", "critical"],
    evidence_ids: list[str],
    summary: str,
    reason_codes: list[str],
) -> EvidenceConflict:
    conflict_hash = _hash_obj(
        {
            "kind": kind,
            "severity": severity,
            "evidence_ids": sorted(evidence_ids),
            "summary": summary,
        }
    )
    return EvidenceConflict(
        conflict_id=f"conflict-{conflict_hash.removeprefix('sha256:')[:12]}",
        conflict_kind=kind,
        severity=severity,
        evidence_ids=sorted(evidence_ids),
        summary=summary,
        reason_codes=reason_codes,
    )


def _request(
    kind: EvidenceRequestKind,
    priority: Literal["low", "medium", "high", "critical"],
    evidence_ids: list[str],
    reason_codes: list[str],
) -> EvidenceRequest:
    request_hash = _hash_obj(
        {"kind": kind, "priority": priority, "evidence_ids": sorted(evidence_ids)}
    )
    request = EvidenceRequest(
        request_id=f"request-{request_hash.removeprefix('sha256:')[:12]}",
        request_kind=kind,
        priority=priority,
        related_evidence_ids=sorted(set(evidence_ids)),
        reason_codes=reason_codes,
    )
    request.to_public_dict()
    return request


def _quality_status(
    record: Mapping[str, object],
    dimension: str,
    *,
    default: EvidenceStatus,
) -> EvidenceStatus:
    value = record.get(dimension)
    quality = record.get("quality")
    if isinstance(quality, Mapping):
        quality_mapping = cast("Mapping[str, object]", quality)
        value = quality_mapping.get(dimension, value)
    return _evidence_status(value if value is not None else default)


def _freshness_default(record: Mapping[str, object]) -> EvidenceStatus:
    if bool(record.get("stale")):
        return "stale"
    return "verified"


def _independence_default(record: Mapping[str, object]) -> EvidenceStatus:
    if (
        bool(record.get("independent_review"))
        or str(record.get("reviewer_status", "")) == "verified"
    ):
        return "verified"
    if _observed_bucket(record.get("observed_bucket", record.get("label"))) == "fixture":
        return "verified_with_limitations"
    return "partially_verified"


def _realism_default(record: Mapping[str, object]) -> EvidenceStatus:
    kind = _evidence_kind(str(record.get("evidence_kind", record.get("record_category", ""))))
    if kind in {"auditops_technical_testing_record", "github_ci_assurance_record"}:
        return "verified"
    if _observed_bucket(record.get("observed_bucket", record.get("label"))) == "fixture":
        return "verified_with_limitations"
    return "partially_verified"


def _review_default(record: Mapping[str, object]) -> EvidenceStatus:
    if bool(record.get("reviewed")) or bool(record.get("independent_review")):
        return "verified"
    return "verified_with_limitations"


def _provenance_default(record: Mapping[str, object]) -> EvidenceStatus:
    if _observed_bucket(record.get("observed_bucket", record.get("label"))) == "observed":
        return "verified"
    return "verified_with_limitations"


def _status_score(status: EvidenceStatus) -> int:
    return {
        "verified": 100,
        "verified_with_limitations": 85,
        "partially_verified": 70,
        "professional_review_required": 60,
        "stale": 45,
        "conflicting": 30,
        "missing": 10,
        "invalid": 0,
    }[status]


def _quality_level(score: int) -> EvidenceQualityLevel:
    if score >= 85:
        return "high"
    if score >= 70:
        return "medium"
    if score >= 45:
        return "low"
    return "insufficient"


def _evidence_kind(value: str) -> EvidenceKind:
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "auditops": "auditops_technical_testing_record",
        "trustops": "trustops_answer_evidence_record",
        "passport": "agent_passport",
        "signal": "continuous_assurance_signal",
        "exposure": "underwriting_exposure_record",
        "incident": "underwriting_incident_profile",
        "github": "github_ci_assurance_record",
        "ci": "github_ci_assurance_record",
        "privacy": "privacy_result",
        "conformance": "conformance_result",
    }
    normalized = aliases.get(normalized, normalized)
    if normalized in EVIDENCE_KINDS:
        return normalized
    return "conformance_result"


def _evidence_status(value: object) -> EvidenceStatus:
    text = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    allowed = get_args(EvidenceStatus)
    if text in allowed:
        return cast("EvidenceStatus", text)
    if text in {"pass", "passed", "ok", "complete"}:
        return "verified"
    if text in {"fail", "failed"}:
        return "invalid"
    return "verified_with_limitations"


def _observed_bucket(value: object) -> Literal["fixture", "synthetic", "observed", "unknown"]:
    text = str(value or "fixture").strip().lower().replace("-", "_").replace(" ", "_")
    if text in {"fixture", "synthetic", "observed", "unknown"}:
        return cast("Literal['fixture', 'synthetic', 'observed', 'unknown']", text)
    return "unknown"


def _edge_strength(score: int) -> Literal["strong", "moderate", "weak"]:
    if score >= 85:
        return "strong"
    if score >= 60:
        return "moderate"
    return "weak"


def _public_id(value: object) -> str:
    if isinstance(value, str) and value and not any(ch.isspace() or ch in "/\\" for ch in value):
        return value
    return "public-anon-001"


def _subject_id(submission: AgentRiskSubmission) -> str:
    agent_hash = str(submission.subject_agent.get("agent_version_hash", "agent-demo"))
    return f"subject-{_hash_obj(agent_hash).removeprefix('sha256:')[:12]}"


def _public_hash(value: object) -> str | None:
    if isinstance(value, str) and value.startswith("sha256:"):
        return value
    return None


def _public_claims(record: Mapping[str, object]) -> dict[str, object]:
    raw_claims = record.get("claims", {})
    if not isinstance(raw_claims, Mapping):
        raw_claims = {}
    allowed_keys = {
        "authority_category",
        "recent_breach",
        "tested_agent_version_hash",
        "dependency_categories",
        "incident_count",
        "near_miss_count",
        "supersedes_evidence_id",
        "control_categories",
        "data_sensitivity_category",
    }
    claims: dict[str, object] = {}
    for key, value in cast("Mapping[object, object]", raw_claims).items():
        key_text = str(key)
        if key_text in allowed_keys:
            claims[key_text] = _claim_value(value)
    for key in allowed_keys:
        if key in record:
            claims.setdefault(key, _claim_value(record[key]))
    assert_underwriting_public_artifact(claims, source="underwriting-evidence-claims.json")
    return claims


def _claim_value(value: object) -> object:
    if isinstance(value, str):
        return value
    if isinstance(value, (bool, int, float)) or value is None:
        return value
    if isinstance(value, list):
        values = cast("list[object]", value)
        return [str(item) for item in values if isinstance(item, (str, bool, int, float))]
    return str(value)


def _redacted_public_projection(record: Mapping[str, object]) -> dict[str, object]:
    projection: dict[str, object] = {}
    for key in sorted(record):
        if key in {
            "claims",
            "quality",
            "evidence_kind",
            "record_category",
            "status",
            "evidence_status",
        }:
            projection[key] = _claim_value(record.get(key))
    return projection or {"record": "source-free"}


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in cast("list[object]", value) if isinstance(item, str)]


def _nodes_by_kind(
    nodes: Sequence[UnderwritingEvidenceNode],
) -> dict[EvidenceKind, list[UnderwritingEvidenceNode]]:
    grouped: dict[EvidenceKind, list[UnderwritingEvidenceNode]] = defaultdict(list)
    for node in nodes:
        grouped[node.evidence_kind].append(node)
    return grouped


def _first(nodes: Sequence[UnderwritingEvidenceNode]) -> UnderwritingEvidenceNode | None:
    return nodes[0] if nodes else None


def _authority_rank(authority: str) -> int:
    text = authority.lower()
    if "financial" in text or "production_write" in text:
        return 5
    if "repository_write" in text:
        return 4
    if "external_action" in text or "customer" in text:
        return 3
    if "read" in text:
        return 2
    if "restricted" in text or "none" in text:
        return 1
    return 0


def _conflict_evidence_ids(conflicts: Sequence[dict[str, object]]) -> list[str]:
    ids: set[str] = set()
    for conflict in conflicts:
        value = conflict.get("evidence_ids", [])
        if isinstance(value, list):
            values = cast("list[object]", value)
            ids.update(item for item in values if isinstance(item, str))
    return sorted(ids)


def _has_low_quality(graph: UnderwritingEvidenceGraph) -> bool:
    return bool(_low_quality_ids(graph))


def _low_quality_ids(graph: UnderwritingEvidenceGraph) -> list[str]:
    ids: list[str] = []
    for node in graph.nodes:
        quality = node.get("quality", {})
        if isinstance(quality, Mapping):
            quality_mapping = cast("Mapping[str, object]", quality)
        else:
            quality_mapping: Mapping[str, object] = {}
        if quality_mapping.get("level") in {"low", "insufficient"}:
            evidence_id = node.get("evidence_id")
            if isinstance(evidence_id, str):
                ids.append(evidence_id)
    return sorted(ids)


def _has_independent_review(graph: UnderwritingEvidenceGraph) -> bool:
    for node in graph.nodes:
        quality = node.get("quality", {})
        if isinstance(quality, Mapping):
            quality_mapping = cast("Mapping[str, object]", quality)
        else:
            quality_mapping: Mapping[str, object] = {}
        if quality_mapping.get("independence") == "verified":
            return True
    return False


def _int_claim(value: object) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return 0


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
