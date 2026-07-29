"""Information-flow label vocabulary."""

from __future__ import annotations

from enum import StrEnum


class InformationLabel(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    SECRETS_ADJACENT = "secrets_adjacent"
    REGULATED = "regulated"
    UNKNOWN = "unknown"


LABEL_RANK: dict[InformationLabel, int] = {
    InformationLabel.PUBLIC: 0,
    InformationLabel.INTERNAL: 1,
    InformationLabel.CONFIDENTIAL: 2,
    InformationLabel.RESTRICTED: 3,
    InformationLabel.SECRETS_ADJACENT: 4,
    InformationLabel.REGULATED: 4,
    InformationLabel.UNKNOWN: 5,
}
