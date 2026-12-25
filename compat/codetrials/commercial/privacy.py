"""Honesty and privacy guard for Commercial Proof assets.

Go-to-market assets are public-facing, so they carry the strongest honesty constraint in the
codebase. This guard rejects three things before any commercial artifact is rendered or written:

1. **Fabricated commercial claims** — fake customers, logos, testimonials, production usage,
   achieved revenue/ARR/savings, incident-prevention, or compliance/certification claims.
2. **Unlabelled money** — any dollar figure that is not clearly marked a hypothesis, an illustrative
   model, a target, or a range. Pricing is a hypothesis until a real buyer pays.
3. **Leaked private/source-free violations** — the same raw keys, secrets, and identifiers the
   exchange guard rejects, so bundled technical samples stay source-free.

The guard fails closed: if a claim cannot be shown to be honestly framed, it is rejected.
"""

from __future__ import annotations

import json
import re
from typing import cast

from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys

# Phrases that assert an unproven commercial reality. Rejected outright.
FABRICATED_CLAIM_SUBSTRINGS: tuple[str, ...] = (
    "customers include",
    "trusted by",
    "as used by",
    "used in production at",
    "in production at",
    "our customers",
    "join thousands",
    "testimonial",
    "case study with",
    "customer logos",
    "logos of",
    "fortune 500 customer",
    "we generated",
    "revenue of $",
    "in revenue",
    "arr of $",
    "we earned",
    "we saved",
    "prevented breaches",
    "guaranteed roi",
    "certified compliant",
    "soc 2 certified",
    "iso 27001 certified",
)

# When a dollar figure appears, at least one of these honesty markers must be nearby.
_MONEY_PATTERN = re.compile(r"\$\s?\d")
HYPOTHESIS_MARKERS: tuple[str, ...] = (
    "hypothesis",
    "illustrative",
    "target",
    "range",
    "estimate",
    "projected",
    "assume",
    "model",
    "not a quote",
    "not an achieved",
)


class CommercialHonestyError(ValueError):
    """Raised when a commercial artifact makes an unproven or unlabelled claim."""


def assert_commercial_public_asset(payload: object, *, source: str) -> None:
    """Reject fabricated claims, unlabelled money, and source-free violations. Fails closed."""
    # Reuse the exchange source-free guard for keys/secrets/identifiers on structured payloads.
    if isinstance(payload, (dict, list)):
        structured = cast("object", payload)
        if find_raw_exchange_keys(structured):
            raise CommercialHonestyError(f"{source}: raw/private keys in commercial artifact")
        assert_exchange_public_artifact(structured, source=source)
    text = payload if isinstance(payload, str) else json.dumps(payload, sort_keys=True, default=str)
    lowered = text.lower()

    fabricated = [claim for claim in FABRICATED_CLAIM_SUBSTRINGS if _phrase_present(claim, lowered)]
    if fabricated:
        raise CommercialHonestyError(
            f"{source}: fabricated commercial claim rejected: {', '.join(fabricated)}")

    if _MONEY_PATTERN.search(text) and not any(marker in lowered for marker in HYPOTHESIS_MARKERS):
        raise CommercialHonestyError(
            f"{source}: money figure is not labelled a hypothesis/illustrative/target")


def _phrase_present(phrase: str, text: str) -> bool:
    """Word-boundary-aware phrase match so, e.g., "our customers" ignores "your customers"."""
    left = r"(?<!\w)" if phrase[:1].isalnum() else ""
    right = r"(?!\w)" if phrase[-1:].isalnum() else ""
    return re.search(left + re.escape(phrase) + right, text) is not None


def is_honestly_framed(payload: object) -> bool:
    """Convenience predicate mirroring :func:`assert_commercial_public_asset`."""
    try:
        assert_commercial_public_asset(payload, source="check")
    except ValueError:
        return False
    return True
