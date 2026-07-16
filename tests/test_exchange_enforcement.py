# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 5: Short-Lived Action Permits, enforcement gateways, and bypass detection."""

from __future__ import annotations

from codetrials.exchange import admission as adm
from codetrials.exchange import gateways as gw
from codetrials.exchange import permits as perm
from codetrials.exchange import policy as pol
from codetrials.exchange.authority import AuthorityEnvelope
from codetrials.exchange.credentials import IdentityResult
from codetrials.exchange.passport import PassportVerification
from codetrials.exchange.privacy import assert_exchange_public_artifact, find_raw_exchange_keys
from codetrials.exchange.schemas import validate_artifact

_AUDIENCE_HASH = "sha256:audience"


def _identity() -> IdentityResult:
    return IdentityResult(
        "verified", "sha256:agent", "sha256:issuer", "sha256:domain", "fixture", "valid",
        "current", "verified", ("EXCHANGE_IDENTITY_VALID",))


def _authority(caps: tuple[str, ...] = ("repository_read",)) -> AuthorityEnvelope:
    return AuthorityEnvelope(
        "organization", "sha256:agent", caps, "single_repository", "direct", "active", "valid",
        ("EXCHANGE_AUTHORITY_VALID",))


def _passport(approved: tuple[str, ...] = ("repository_read",)) -> PassportVerification:
    return PassportVerification(
        "valid", "healthy", "sha256:agent", "sha256:issuer", ("EXCHANGE_PASSPORT_VALID",),
        approved, ())


def _allow_decision(capability: str = "repository_read",
                    surface: str = "github") -> adm.AdmissionDecision:
    request = adm.AdmissionRequest("req-1", "enterprise-github", capability, surface)
    return adm.admit(request, identity=_identity(), authority=_authority((capability,)),
                     passport=_passport((capability,)),
                     policy=pol.default_policy("enterprise-github"))


def _permit(**over: object) -> dict[str, object]:
    decision = _allow_decision()
    permit = perm.issue_permit(decision, audience_hash=_AUDIENCE_HASH, subject_hash="sha256:agent")
    assert permit is not None
    permit.update(over)
    if over:
        permit["signature"] = perm.sign_canonical({k: v for k, v in permit.items()
                                                    if k != "signature"})
    return permit


def test_permit_only_for_allow() -> None:
    approval = adm.admit(
        adm.AdmissionRequest("r", "enterprise-github", "repository_write", "github"),
        identity=_identity(), authority=_authority(("repository_write",)),
        passport=PassportVerification("valid", "healthy", "sha256:agent", "sha256:issuer",
                                      (), (), ("repository_write",)),
        policy=pol.default_policy("enterprise-github"))
    assert approval.decision == "require_approval"
    assert perm.issue_permit(approval, audience_hash=_AUDIENCE_HASH,
                             subject_hash="sha256:agent") is None


def test_permit_roundtrip_and_schema() -> None:
    permit = _permit()
    assert validate_artifact("action_permit", permit)["valid"]
    assert find_raw_exchange_keys(permit) == []
    assert_exchange_public_artifact(permit, source="permit.json")
    result = perm.verify_permit(permit, capability="repository_read", surface="github",
                                audience_hash=_AUDIENCE_HASH)
    assert result.ok


def test_permit_single_use() -> None:
    permit = _permit()
    spent: set[str] = set()
    assert perm.verify_permit(permit, capability="repository_read", surface="github",
                              audience_hash=_AUDIENCE_HASH, spent_cache=spent).ok
    replayed = perm.verify_permit(permit, capability="repository_read", surface="github",
                                  audience_hash=_AUDIENCE_HASH, spent_cache=spent)
    assert replayed.permit_status == "spent"


def test_permit_attacks() -> None:
    # tampered
    tampered = _permit()
    tampered["capability_category"] = "secret_access"
    assert perm.verify_permit(tampered, capability="secret_access", surface="github",
                              audience_hash=_AUDIENCE_HASH).permit_status == "invalid"
    # wrong surface
    assert perm.verify_permit(_permit(), capability="repository_read", surface="ci",
                              audience_hash=_AUDIENCE_HASH).permit_status == "mismatch"
    # expired
    assert perm.verify_permit(_permit(expires_at="2020-01-01T00:00:00Z"),
                              capability="repository_read", surface="github",
                              audience_hash=_AUDIENCE_HASH).permit_status == "expired"


def test_gateway_allows_valid_permit() -> None:
    action = gw.GatewayAction("repository_read", "github", _AUDIENCE_HASH)
    result = gw.enforce("github_app", action, _permit())
    assert result.allowed
    assert not result.bypass_detected
    assert gw.sign_canonical  # module wires shared signing


def test_gateway_detects_missing_permit_bypass() -> None:
    action = gw.GatewayAction("repository_read", "github", _AUDIENCE_HASH)
    result = gw.enforce("github_app", action, None)
    assert not result.allowed
    assert result.bypass_detected
    assert "EXCHANGE_BYPASS_DETECTED" in result.reason_codes


def test_gateway_rejects_wrong_surface_for_mode() -> None:
    # A github permit presented to an MCP proxy is a bypass attempt.
    action = gw.GatewayAction("mcp_tool_call", "mcp", _AUDIENCE_HASH)
    result = gw.enforce("mcp_proxy", action, _permit())
    assert result.bypass_detected
    # And a github action must not be fronted by the MCP proxy at all.
    off_surface = gw.GatewayAction("repository_read", "github", _AUDIENCE_HASH)
    assert gw.enforce("mcp_proxy", off_surface, _permit()).bypass_detected


def test_enforcement_receipt_is_source_free() -> None:
    action = gw.GatewayAction("repository_read", "github", _AUDIENCE_HASH)
    result = gw.enforce("github_app", action, _permit())
    assert_exchange_public_artifact(result.to_public_dict(), source="enforcement.json")
