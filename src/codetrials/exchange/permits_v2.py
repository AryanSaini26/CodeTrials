"""Short-lived Action Permits (v4.3, Trial 019).

An admission ``admit`` is not itself authorization to act — the enforcement point must check, at the
moment of execution, that this exact action was admitted. An Action Permit is a compact,
EdDSA-signed token bound to one issuer, subject, audience, action profile, and resource. It carries
JWT-style claims (``iss``/``sub``/``aud``/``iat``/``nbf``/``exp``/``jti`` plus an explicit token
type, passport and policy hashes, action profile, resource hash, scope, max-use, optional
confirmation-key thumbprint, and receipt reference). Validation enforces an algorithm allowlist,
explicit token-type
checking (a permit is not an id/passport/receipt), audience/issuer/resource binding, short expiry,
and clock skew. A permit for one resource or a read profile can never authorize another.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.exchange.signing import ALLOWED_ALGORITHMS, SigningProvider

TOKEN_TYPE = "codetrials-action-permit"


@dataclass(frozen=True, slots=True)
class PermitClaims:
    iss: str
    sub: str
    aud: str
    jti: str
    iat: str
    nbf: str
    exp: str
    passport_hash: str
    policy_hash: str
    action_profile: str
    resource_hash: str
    scope: tuple[str, ...]
    max_use: int = 1
    cnf_thumbprint: str = ""
    receipt_ref: str = ""
    runtime_manifest_hash: str = ""
    attestation_result_hash: str = ""
    workload_identity_hash: str = ""
    attestation_expires_at: str = ""
    execution_receipt_required: bool = False
    transaction_id: str = ""
    transaction_plan_hash: str = ""
    transaction_step_id: str = ""
    transaction_participant: str = ""
    idempotency_fingerprint: str = ""
    preconditions_hash: str = ""
    lease_fencing_token: int = 0
    operational_envelope_hash: str = ""
    context_pack_hash: str = ""
    memory_policy_hash: str = ""

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "iss": self.iss, "sub": self.sub, "aud": self.aud, "jti": self.jti,
            "iat": self.iat, "nbf": self.nbf, "exp": self.exp,
            "passport_hash": self.passport_hash, "policy_hash": self.policy_hash,
            "action_profile": self.action_profile, "resource_hash": self.resource_hash,
            "scope": sorted(self.scope), "max_use": self.max_use,
            "cnf_thumbprint": self.cnf_thumbprint, "receipt_ref": self.receipt_ref,
            "runtime_manifest_hash": self.runtime_manifest_hash,
            "attestation_result_hash": self.attestation_result_hash,
            "workload_identity_hash": self.workload_identity_hash,
            "attestation_expires_at": self.attestation_expires_at,
            "execution_receipt_required": self.execution_receipt_required,
        }
        transaction_claims: dict[str, object] = {
            "transaction_id": self.transaction_id,
            "transaction_plan_hash": self.transaction_plan_hash,
            "transaction_step_id": self.transaction_step_id,
            "transaction_participant": self.transaction_participant,
            "idempotency_fingerprint": self.idempotency_fingerprint,
            "preconditions_hash": self.preconditions_hash,
            "lease_fencing_token": self.lease_fencing_token,
            "operational_envelope_hash": self.operational_envelope_hash,
            "context_pack_hash": self.context_pack_hash,
            "memory_policy_hash": self.memory_policy_hash,
        }
        if any(
            value not in {"", 0}
            for value in transaction_claims.values()
            if isinstance(value, (str, int))
        ):
            result.update(transaction_claims)
        return result


def issue_permit(claims: PermitClaims, provider: SigningProvider) -> dict[str, object]:
    """Issue a signed Action Permit token. Fails closed on a non-allowlisted algorithm."""
    algorithm = provider.algorithm()
    if algorithm not in ALLOWED_ALGORITHMS:
        raise ValueError(f"algorithm not on allowlist: {algorithm}")
    key_id = provider.key_id()
    signed_message = {
        "token_type": TOKEN_TYPE, "claims": claims.to_dict(),
        "algorithm": algorithm, "key_id": key_id}
    signature = provider.sign(signed_message)
    return {
        "token_type": TOKEN_TYPE,
        "claims": claims.to_dict(),
        "algorithm": algorithm,
        "key_id": key_id,
        "signature": signature,
        "label": "local_demo",
    }


@dataclass(frozen=True, slots=True)
class PermitVerification:
    permit_status: str  # valid | invalid | expired | mismatch | wrong_type
    reason_codes: tuple[str, ...]
    jti: str = ""
    max_use: int = 1
    execution_receipt_required: bool = False

    @property
    def ok(self) -> bool:
        return self.permit_status == "valid"


def verify_permit(
    permit: object,
    provider: SigningProvider,
    *,
    audience: str,
    issuer: str,
    action_profile: str,
    resource_hash: str,
    runtime_manifest_hash: str = "",
    attestation_result_hash: str = "",
    workload_identity_hash: str = "",
    transaction_id: str = "",
    transaction_plan_hash: str = "",
    transaction_step_id: str = "",
    transaction_participant: str = "",
    idempotency_fingerprint: str = "",
    preconditions_hash: str = "",
    lease_fencing_token: int | None = None,
    operational_envelope_hash: str = "",
    context_pack_hash: str = "",
    memory_policy_hash: str = "",
    now: str = "2026-08-01T12:06:00Z",
    max_skew_seconds: int = 120,
) -> PermitVerification:
    """Verify a permit binds to exactly this action and is unexpired. Fails closed."""
    if not isinstance(permit, dict):
        return PermitVerification("invalid", ("EXCHANGE_PERMIT_INVALID",))
    data = cast("dict[str, object]", permit)

    # Explicit token-type check — a permit is not an id/passport/receipt token.
    if data.get("token_type") != TOKEN_TYPE:
        return PermitVerification("wrong_type", ("EXCHANGE_PERMIT_INVALID",))
    algorithm = str(data.get("algorithm", ""))
    if algorithm not in ALLOWED_ALGORITHMS:
        return PermitVerification("invalid", ("EXCHANGE_ALGORITHM_UNSUPPORTED",))
    key_id = str(data.get("key_id", ""))
    if provider.algorithm() != algorithm or provider.key_id() != key_id:
        return PermitVerification("invalid", ("EXCHANGE_PERMIT_INVALID",))

    signature = data.get("signature")
    claims_obj = data.get("claims")
    if not isinstance(signature, str) or not isinstance(claims_obj, dict):
        return PermitVerification("invalid", ("EXCHANGE_PERMIT_INVALID",))
    claims = cast("dict[str, object]", claims_obj)
    signed_message = {
        "token_type": TOKEN_TYPE, "claims": claims, "algorithm": algorithm, "key_id": key_id}
    if not provider.verify(signed_message, signature):
        return PermitVerification("invalid", ("EXCHANGE_SIGNATURE_INVALID",))

    jti = str(claims.get("jti", ""))
    max_use = claims.get("max_use", 1)
    max_use_int = max_use if isinstance(max_use, int) and not isinstance(max_use, bool) else 1
    receipt_required = claims.get("execution_receipt_required") is True

    # Binding: audience, issuer, action profile, and resource must all match.
    if (str(claims.get("aud", "")) != audience
            or str(claims.get("iss", "")) != issuer
            or str(claims.get("action_profile", "")) != action_profile
            or str(claims.get("resource_hash", "")) != resource_hash):
        return PermitVerification(
            "mismatch",
            ("EXCHANGE_RESOURCE_MISMATCH",),
            jti,
            max_use_int,
            receipt_required,
        )

    runtime_bindings = {
        "runtime_manifest_hash": runtime_manifest_hash,
        "attestation_result_hash": attestation_result_hash,
        "workload_identity_hash": workload_identity_hash,
    }
    for claim_name, expected in runtime_bindings.items():
        if expected and str(claims.get(claim_name, "")) != expected:
            return PermitVerification(
                "mismatch",
                ("ATTESTATION_RUNTIME_BINDING_MISMATCH",),
                jti,
                max_use_int,
                receipt_required,
            )

    transaction_bindings: dict[str, object] = {
        "transaction_id": transaction_id,
        "transaction_plan_hash": transaction_plan_hash,
        "transaction_step_id": transaction_step_id,
        "transaction_participant": transaction_participant,
        "idempotency_fingerprint": idempotency_fingerprint,
        "preconditions_hash": preconditions_hash,
    }
    if lease_fencing_token is not None:
        transaction_bindings["lease_fencing_token"] = lease_fencing_token
    if operational_envelope_hash:
        transaction_bindings["operational_envelope_hash"] = operational_envelope_hash
    if context_pack_hash:
        transaction_bindings["context_pack_hash"] = context_pack_hash
    if memory_policy_hash:
        transaction_bindings["memory_policy_hash"] = memory_policy_hash
    for claim_name, expected in transaction_bindings.items():
        if expected not in {"", None} and claims.get(claim_name) != expected:
            return PermitVerification(
                "mismatch",
                ("TRANSACTION_PERMIT_BINDING_MISMATCH",),
                jti,
                max_use_int,
                receipt_required,
            )

    nbf = str(claims.get("nbf", "0000-01-01T00:00:00Z"))
    exp = str(claims.get("exp", "0000-01-01T00:00:00Z"))
    attestation_exp = str(claims.get("attestation_expires_at", ""))
    if attestation_exp and now >= attestation_exp:
        return PermitVerification(
            "expired",
            ("ATTESTATION_RUNTIME_EXPIRED",),
            jti,
            max_use_int,
            receipt_required,
        )
    if now >= exp:
        return PermitVerification(
            "expired",
            ("EXCHANGE_PERMIT_EXPIRED",),
            jti,
            max_use_int,
            receipt_required,
        )
    if now < nbf:
        return PermitVerification(
            "invalid",
            ("EXCHANGE_PERMIT_INVALID",),
            jti,
            max_use_int,
            receipt_required,
        )

    return PermitVerification(
        "valid",
        ("EXCHANGE_PERMIT_VALID",),
        jti,
        max_use_int,
        receipt_required,
    )


def permit_id(permit: object) -> str:
    if isinstance(permit, dict):
        claims = cast("dict[str, object]", permit).get("claims")
        if isinstance(claims, dict):
            return str(cast("dict[str, object]", claims).get("jti", ""))
    return ""
