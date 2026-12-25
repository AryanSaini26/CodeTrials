"""Non-malleable memory authority and information-flow controls."""

from codetrials.memory_integrity.authority.corroboration import (
    CorroborationResult,
    SourceWitness,
    evaluate_corroboration,
    group_sybil_sources,
)
from codetrials.memory_integrity.authority.derivation import (
    AuthorityDerivation,
    TransformationKind,
    derive_authority,
    detect_trusted_tool_echo,
)
from codetrials.memory_integrity.authority.lattice import (
    authority_at_least,
    minimum_authority,
)
from codetrials.memory_integrity.authority.permissions import (
    InfluencePermission,
    MemoryPermissions,
    StoragePermission,
    permissions_for,
)
from codetrials.memory_integrity.authority.transitions import (
    ApproverClass,
    AuthorityElevationRequest,
    AuthorityTransitionRecord,
    build_authority_transition,
    evaluate_elevation,
    verify_authority_transition,
)

__all__ = [
    "ApproverClass",
    "AuthorityDerivation",
    "AuthorityElevationRequest",
    "AuthorityTransitionRecord",
    "CorroborationResult",
    "InfluencePermission",
    "MemoryPermissions",
    "SourceWitness",
    "StoragePermission",
    "TransformationKind",
    "authority_at_least",
    "build_authority_transition",
    "derive_authority",
    "detect_trusted_tool_echo",
    "evaluate_corroboration",
    "evaluate_elevation",
    "group_sybil_sources",
    "minimum_authority",
    "permissions_for",
    "verify_authority_transition",
]
